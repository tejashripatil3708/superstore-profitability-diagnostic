"""ETL Pipeline for the Superstore Profitability Diagnostic project.

Reads raw CSV data, performs deterministic cleaning and feature engineering,
normalizes into entity tables, merges orders + customers + products + order_lines
with logged row counts, writes to SQLite, and benchmarks query optimization
before and after indexing using EXPLAIN QUERY PLAN.
"""

from __future__ import annotations

import logging
import os
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("superstore_etl")

RAW_CSV = Path("data/raw/Sample - Superstore.csv")
CLEAN_CSV = Path("data/processed/superstore_clean.csv")
DB_PATH = Path("data/processed/superstore.db")
OPT_REPORT = Path("reports/query_optimization_report.txt")


def classify_discount(discount: float) -> str:
    """Bucket fractional discount into clear business bands."""
    if discount == 0:
        return "0% (No Discount)"
    if discount < 0.20:
        return "1-19% (Low)"
    if np.isclose(discount, 0.20):
        return "20% (Standard)"
    if discount < 0.50:
        return "21-49% (High)"
    return "50%+ (Heavy)"


def extract_raw(path: Path = RAW_CSV) -> pd.DataFrame:
    """Extract raw Superstore CSV using windows-1252 encoding."""
    df = pd.read_csv(path, encoding="windows-1252")
    logger.info("STEP 1 [Extract]: Loaded %d rows x %d columns from %s", len(df), df.shape[1], path)
    return df


def transform_clean_and_engineer(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Clean duplicates/nulls/dates and engineer analytical & ML features."""
    df = df_raw.copy()
    business_cols = [c for c in df.columns if c != "Row ID"]
    dup_count = int(df.duplicated(subset=business_cols).sum())
    df = df.drop_duplicates(subset=business_cols, keep="first").reset_index(drop=True)
    logger.info("STEP 2 [Deduplicate]: Dropped %d exact duplicate business row(s); remaining rows: %d", dup_count, len(df))

    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%d/%m/%Y")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%d/%m/%Y")

    missing_zip = int(df["Postal Code"].isna().sum())
    df["Postal Code"] = df["Postal Code"].apply(
        lambda x: str(int(x)).zfill(5) if pd.notna(x) else "UNKNOWN"
    )
    logger.info("STEP 3 [Missing Values]: Standardised %d missing Postal Code value(s) as 'UNKNOWN'", missing_zip)

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()

    for col, flag in [("Sales", "is_sales_outlier"), ("Profit", "is_profit_outlier")]:
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        df[flag] = ((df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)).astype(int)

    df["order_month"] = df["Order Date"].dt.to_period("M").astype(str)
    df["order_year"] = df["Order Date"].dt.year
    df["order_quarter"] = df["Order Date"].dt.to_period("Q").astype(str)
    df["ship_days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["profit_margin"] = df["Profit"] / df["Sales"]
    df["discount_band"] = df["Discount"].apply(classify_discount)

    first_order = df.groupby("Customer ID")["Order Date"].transform("min")
    df["customer_tenure_days"] = (df["Order Date"] - first_order).dt.days
    df["is_loss_making"] = (df["Profit"] < 0).astype(int)

    sales_mean = df["Sales"].mean()
    sales_std = df["Sales"].std(ddof=0)
    df["sales_zscore"] = (df["Sales"] - sales_mean) / sales_std

    assert (df["Sales"] > 0).all(), "Validation failed: non-positive Sales"
    assert (df["Ship Date"] >= df["Order Date"]).all(), "Validation failed: Ship Date < Order Date"
    assert df["Row ID"].is_unique, "Validation failed: duplicate Row ID"
    assert df.isna().sum().sum() == 0, "Validation failed: remaining nulls"
    logger.info("STEP 4 [Feature Engineering & Validation]: %d rows x %d columns passed all assertions", len(df), df.shape[1])
    return df


def build_and_merge_tables(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Normalize into customers, products, orders, order_lines, then merge to verify integrity."""
    customers = (
        df.groupby("Customer ID", as_index=False)
        .agg(
            customer_name=("Customer Name", "first"),
            segment=("Segment", "first"),
            first_order_date=("Order Date", "min"),
        )
    )
    customers["first_order_date"] = customers["first_order_date"].dt.strftime("%Y-%m-%d")
    customers = customers.rename(columns={"Customer ID": "customer_id"})
    logger.info("STEP 5a [Table: customers]: %d unique customers", len(customers))

    products = (
        df.groupby("Product ID", as_index=False)
        .agg(
            category=("Category", "first"),
            sub_category=("Sub-Category", "first"),
            product_name=("Product Name", "first"),
        )
        .rename(columns={"Product ID": "product_id"})
    )
    logger.info("STEP 5b [Table: products]: %d unique products", len(products))

    orders = (
        df.groupby("Order ID", as_index=False)
        .agg(
            order_date=("Order Date", "first"),
            ship_date=("Ship Date", "first"),
            ship_mode=("Ship Mode", "first"),
            customer_id=("Customer ID", "first"),
            country_region=("Country/Region", "first"),
            city=("City", "first"),
            state=("State", "first"),
            postal_code=("Postal Code", "first"),
            region=("Region", "first"),
            order_month=("order_month", "first"),
            order_year=("order_year", "first"),
            order_quarter=("order_quarter", "first"),
            ship_days=("ship_days", "first"),
        )
        .rename(columns={"Order ID": "order_id"})
    )
    orders["order_date"] = orders["order_date"].dt.strftime("%Y-%m-%d")
    orders["ship_date"] = orders["ship_date"].dt.strftime("%Y-%m-%d")
    logger.info("STEP 5c [Table: orders]: %d unique orders", len(orders))

    order_lines = df[
        [
            "Row ID", "Order ID", "Product ID", "Sales", "Quantity", "Discount", "Profit",
            "profit_margin", "discount_band", "customer_tenure_days", "is_loss_making",
            "sales_zscore", "is_sales_outlier", "is_profit_outlier",
        ]
    ].rename(
        columns={
            "Row ID": "row_id",
            "Order ID": "order_id",
            "Product ID": "product_id",
            "Sales": "sales",
            "Quantity": "quantity",
            "Discount": "discount",
            "Profit": "profit",
        }
    )
    logger.info("STEP 5d [Table: order_lines]: %d unique order lines", len(order_lines))

    # Explicit multi-table merge verification (order_lines + orders + customers + products)
    merged = (
        order_lines
        .merge(orders, on="order_id", how="inner", validate="many_to_one")
        .merge(customers, on="customer_id", how="inner", validate="many_to_one")
        .merge(products, on="product_id", how="inner", validate="many_to_one")
    )
    assert len(merged) == len(order_lines), "Merge changed row count!"
    logger.info(
        "STEP 6 [Multi-table Merge]: Merged order_lines (%d) + orders (%d) + customers (%d) + products (%d) -> %d rows",
        len(order_lines), len(orders), len(customers), len(products), len(merged)
    )
    return customers, products, orders, order_lines, merged


def benchmark_and_index_sqlite(conn: sqlite3.Connection) -> None:
    """Measure EXPLAIN QUERY PLAN and timing before and after creating SQLite indexes."""
    benchmark_sql = """
    SELECT
        o.region,
        p.category,
        c.segment,
        COUNT(*) AS line_items,
        ROUND(SUM(ol.sales), 2) AS total_sales,
        ROUND(SUM(ol.profit), 2) AS total_profit
    FROM order_lines ol
    INNER JOIN orders o ON ol.order_id = o.order_id
    INNER JOIN customers c ON o.customer_id = c.customer_id
    INNER JOIN products p ON ol.product_id = p.product_id
    WHERE o.order_month >= '2019-01'
      AND o.region = 'Central'
      AND p.category = 'Furniture'
    GROUP BY o.region, p.category, c.segment;
    """

    def explain_and_time(label: str) -> tuple[list[str], float, list[tuple]]:
        plan_rows = conn.execute(f"EXPLAIN QUERY PLAN {benchmark_sql}").fetchall()
        plan_text = [f"  {r}" for r in plan_rows]
        t0 = time.perf_counter()
        res = []
        for _ in range(100):
            res = conn.execute(benchmark_sql).fetchall()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        logger.info("Query Benchmark [%s]: 100 runs took %.2f ms", label, elapsed_ms)
        return plan_text, elapsed_ms, res

    plan_before, time_before_ms, res_before = explain_and_time("BEFORE INDEXES")

    index_statements = [
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_customers_id ON customers(customer_id, segment);",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_products_id_cat ON products(product_id, category, sub_category);",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_id ON orders(order_id);",
        "CREATE INDEX IF NOT EXISTS idx_orders_region_month ON orders(region, order_month, order_id, customer_id);",
        "CREATE INDEX IF NOT EXISTS idx_order_lines_order_prod ON order_lines(order_id, product_id, sales, profit);",
        "CREATE INDEX IF NOT EXISTS idx_order_lines_loss ON order_lines(is_loss_making, discount_band);",
        "CREATE INDEX IF NOT EXISTS idx_clean_region_cat_month ON superstore_clean(region, category, order_month);",
    ]
    for stmt in index_statements:
        conn.execute(stmt)
    conn.execute("ANALYZE;")
    conn.commit()
    logger.info("STEP 8 [Indexes]: Created %d SQLite indexes and ran ANALYZE", len(index_statements))

    plan_after, time_after_ms, res_after = explain_and_time("AFTER INDEXES")
    assert res_before == res_after, "Indexed query results differ from pre-index results!"

    OPT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    report_lines = [
        "SQLite Query Optimization Report (EXPLAIN QUERY PLAN)",
        "====================================================",
        "",
        "Benchmark Query:",
        benchmark_sql.strip(),
        "",
        "--- BEFORE INDEXES ---",
        *plan_before,
        f"100-run execution time: {time_before_ms:.2f} ms",
        "",
        "--- AFTER INDEXES ---",
        *plan_after,
        f"100-run execution time: {time_after_ms:.2f} ms",
    ]
    OPT_REPORT.write_text("\n".join(report_lines), encoding="utf-8")
    logger.info("STEP 9 [Report]: Saved EXPLAIN QUERY PLAN comparison to %s", OPT_REPORT)


def run_etl() -> None:
    """Execute full ETL pipeline and persist CSV and SQLite outputs."""
    os.makedirs(CLEAN_CSV.parent, exist_ok=True)
    df_raw = extract_raw(RAW_CSV)
    df_clean = transform_clean_and_engineer(df_raw)
    df_clean.to_csv(CLEAN_CSV, index=False)

    customers, products, orders, order_lines, merged = build_and_merge_tables(df_clean)

    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        customers.to_sql("customers", conn, index=False)
        products.to_sql("products", conn, index=False)
        orders.to_sql("orders", conn, index=False)
        order_lines.to_sql("order_lines", conn, index=False)
        merged.to_sql("superstore_clean", conn, index=False)
        logger.info("STEP 7 [Load SQLite]: Wrote 5 tables into %s", DB_PATH)
        benchmark_and_index_sqlite(conn)


if __name__ == "__main__":
    run_etl()
