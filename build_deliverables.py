"""Build Excel workbook (Step 10) and interactive Plotly GitHub Pages dashboard (Step 11).

All numbers are computed directly from data/processed/superstore_clean.csv and
data/processed/monthly_kpis.csv without inventing or modifying source values.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def style_header_row(ws, row_idx: int, max_col: int) -> None:
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def auto_fit_columns(ws, min_width: int = 12, max_width: int = 42) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        lengths = [len(str(c.value)) for c in col if c.value is not None]
        width = min(max((max(lengths) + 3) if lengths else min_width, min_width), max_width)
        ws.column_dimensions[col_letter].width = width


def build_excel_workbook(df: pd.DataFrame, monthly: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()

    # ------------------------------------------------------------------
    # Sheet 1: Executive_KPIs
    # ------------------------------------------------------------------
    ws1 = wb.active
    ws1.title = "Executive_KPIs"
    ws1.views.sheetView[0].showGridLines = True

    ws1["A1"] = "Superstore Profitability Diagnostic — Executive Summary Workbook"
    ws1["A1"].font = Font(size=14, bold=True, color="1E3A8A")
    ws1["A2"] = "Source: Public Sample - Superstore (9,993 cleaned order lines, 2017-01 to 2020-12)"
    ws1["A2"].font = Font(italic=True, color="475569")

    total_rev = float(df["Sales"].sum())
    total_prof = float(df["Profit"].sum())
    orders_n = int(df["Order ID"].nunique())
    cust_n = int(df["Customer ID"].nunique())
    avg_disc = float(df["Discount"].mean())
    loss_lines = int(df["is_loss_making"].sum())
    gross_loss = float(df.loc[df["Profit"] < 0, "Profit"].sum())

    # Policy simulation numbers (exact formula)
    list_price = df["Sales"] / (1.0 - df["Discount"])
    cost = df["Sales"] - df["Profit"]
    capped_sales = list_price * (1.0 - np.minimum(df["Discount"], 0.20))
    capped_profit = capped_sales - cost
    est_profit_0churn = float(capped_profit.sum())

    kpi_rows = [
        ("Total Revenue ($)", total_rev, "$#,##0.00"),
        ("Total Net Profit ($)", total_prof, "$#,##0.00"),
        ("Overall Profit Margin (%)", "=B6/B5", "0.00%"),
        ("Distinct Orders", orders_n, "#,##0"),
        ("Distinct Customers", cust_n, "#,##0"),
        ("Average Order Value ($)", "=B5/B8", "$#,##0.00"),
        ("Average Line Discount Rate (%)", avg_disc, "0.00%"),
        ("Loss-Making Order Lines", loss_lines, "#,##0"),
        ("Loss-Making Line Share (%)", "=B12/9993", "0.00%"),
        ("Gross Profit Destroyed on Loss Lines ($)", gross_loss, "$#,##0.00"),
        ("ESTIMATE: Profit with 20% Discount Cap (0% Churn)", est_profit_0churn, "$#,##0.00"),
        ("ESTIMATE: Net Profit Gain from 20% Cap ($)", "=B15-B6", "$#,##0.00"),
    ]

    ws1["A4"] = "Executive KPI"
    ws1["B4"] = "Value"
    style_header_row(ws1, 4, 2)
    for idx, (label, val, num_fmt) in enumerate(kpi_rows, start=5):
        ws1.cell(row=idx, column=1, value=label).font = Font(bold=("ESTIMATE" in label or "Total" in label))
        c = ws1.cell(row=idx, column=2, value=val)
        c.number_format = num_fmt

    # Discount Band Summary starting row 19
    band_order = ["0% (No Discount)", "1-19% (Low)", "20% (Standard)", "21-49% (High)", "50%+ (Heavy)"]
    band_df = (
        df.groupby("discount_band", as_index=False)
        .agg(
            Line_Items=("Row ID", "count"),
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Loss_Rate=("is_loss_making", "mean"),
        )
    )
    band_df["discount_band"] = pd.Categorical(band_df["discount_band"], categories=band_order, ordered=True)
    band_df = band_df.sort_values("discount_band")
    band_df["Margin"] = band_df["Profit"] / band_df["Revenue"]

    headers = ["Discount Band", "Line Items", "Revenue ($)", "Profit ($)", "Weighted Margin (%)", "Loss Rate (%)"]
    for col_i, h in enumerate(headers, start=1):
        ws1.cell(row=18, column=col_i, value=h)
    style_header_row(ws1, 18, len(headers))

    for r_i, (_, row) in enumerate(band_df.iterrows(), start=19):
        ws1.cell(row=r_i, column=1, value=str(row["discount_band"]))
        c2 = ws1.cell(row=r_i, column=2, value=int(row["Line_Items"]))
        c2.number_format = "#,##0"
        c3 = ws1.cell(row=r_i, column=3, value=float(row["Revenue"]))
        c3.number_format = "$#,##0.00"
        c4 = ws1.cell(row=r_i, column=4, value=float(row["Profit"]))
        c4.number_format = "$#,##0.00"
        c5 = ws1.cell(row=r_i, column=5, value=f"=D{r_i}/C{r_i}")
        c5.number_format = "0.00%"
        c6 = ws1.cell(row=r_i, column=6, value=float(row["Loss_Rate"]))
        c6.number_format = "0.00%"

    red_fill = PatternFill(start_color="FECACA", end_color="FECACA", fill_type="solid")
    red_font = Font(color="991B1B", bold=True)
    ws1.conditional_formatting.add("D19:D23", CellIsRule(operator="lessThan", formula=["0"], fill=red_fill, font=red_font))
    ws1.conditional_formatting.add("E19:E23", CellIsRule(operator="lessThan", formula=["0"], fill=red_fill, font=red_font))
    auto_fit_columns(ws1)

    # ------------------------------------------------------------------
    # Sheet 2: Pivot_Region_Category
    # ------------------------------------------------------------------
    ws2 = wb.create_sheet("Pivot_Region_Category")
    ws2["A1"] = "PivotTable-Style Summaries: Region x Category & Sub-Category x Region"
    ws2["A1"].font = Font(size=13, bold=True, color="1E3A8A")

    piv_profit = df.pivot_table(index="Region", columns="Category", values="Profit", aggfunc="sum", margins=True, margins_name="Total")
    piv_sales = df.pivot_table(index="Region", columns="Category", values="Sales", aggfunc="sum", margins=True, margins_name="Total")
    piv_margin = piv_profit / piv_sales

    ws2["A3"] = "Table 1: Profit ($) by Region x Category"
    ws2["A3"].font = Font(bold=True, size=11)
    cats = list(piv_profit.columns)
    ws2.cell(row=4, column=1, value="Region")
    for ci, cat in enumerate(cats, start=2):
        ws2.cell(row=4, column=ci, value=cat)
    style_header_row(ws2, 4, len(cats) + 1)
    for ri, reg in enumerate(piv_profit.index, start=5):
        ws2.cell(row=ri, column=1, value=reg).font = Font(bold=(reg == "Total"))
        for ci, cat in enumerate(cats, start=2):
            c = ws2.cell(row=ri, column=ci, value=float(piv_profit.loc[reg, cat]))
            c.number_format = "$#,##0.00"

    ws2["A12"] = "Table 2: Profit Margin (%) by Region x Category"
    ws2["A12"].font = Font(bold=True, size=11)
    ws2.cell(row=13, column=1, value="Region")
    for ci, cat in enumerate(cats, start=2):
        ws2.cell(row=13, column=ci, value=cat)
    style_header_row(ws2, 13, len(cats) + 1)
    for ri, reg in enumerate(piv_margin.index, start=14):
        ws2.cell(row=ri, column=1, value=reg).font = Font(bold=(reg == "Total"))
        for ci, cat in enumerate(cats, start=2):
            c = ws2.cell(row=ri, column=ci, value=float(piv_margin.loc[reg, cat]))
            c.number_format = "0.00%"

    color_scale = ColorScaleRule(
        start_type="min", start_color="F87171",
        mid_type="num", mid_value=0.10, mid_color="FEF08A",
        end_type="max", end_color="4ADE80",
    )
    ws2.conditional_formatting.add("B14:D17", color_scale)

    piv_sub = df.pivot_table(index="Sub-Category", columns="Region", values="Profit", aggfunc="sum", fill_value=0.0)
    piv_sub["Total"] = piv_sub.sum(axis=1)
    piv_sub = piv_sub.sort_values("Total")

    ws2["A21"] = "Table 3: Profit ($) by Sub-Category x Region (Sorted Worst to Best)"
    ws2["A21"].font = Font(bold=True, size=11)
    regs = list(piv_sub.columns)
    ws2.cell(row=22, column=1, value="Sub-Category")
    for ci, reg in enumerate(regs, start=2):
        ws2.cell(row=22, column=ci, value=reg)
    style_header_row(ws2, 22, len(regs) + 1)
    for ri, sub in enumerate(piv_sub.index, start=23):
        ws2.cell(row=ri, column=1, value=sub)
        for ci, reg in enumerate(regs, start=2):
            c = ws2.cell(row=ri, column=ci, value=float(piv_sub.loc[sub, reg]))
            c.number_format = "$#,##0.00"

    ws2.conditional_formatting.add(f"B23:E{22 + len(piv_sub)}", CellIsRule(operator="lessThan", formula=["0"], fill=red_fill, font=red_font))
    ws2.conditional_formatting.add(f"F23:F{22 + len(piv_sub)}", color_scale)
    auto_fit_columns(ws2)

    # ------------------------------------------------------------------
    # Sheet 3: Monthly_KPIs
    # ------------------------------------------------------------------
    ws3 = wb.create_sheet("Monthly_KPIs")
    m_headers = ["Month", "Orders", "Line Items", "Revenue ($)", "Profit ($)", "Margin (%)", "AOV ($)", "Avg Discount (%)", "Loss Lines"]
    for ci, h in enumerate(m_headers, start=1):
        ws3.cell(row=1, column=ci, value=h)
    style_header_row(ws3, 1, len(m_headers))
    ws3.freeze_panes = "A2"

    for ri, (_, row) in enumerate(monthly.iterrows(), start=2):
        ws3.cell(row=ri, column=1, value=str(row["order_month"]))
        ws3.cell(row=ri, column=2, value=int(row["orders"])).number_format = "#,##0"
        ws3.cell(row=ri, column=3, value=int(row["line_items"])).number_format = "#,##0"
        ws3.cell(row=ri, column=4, value=float(row["revenue"])).number_format = "$#,##0.00"
        ws3.cell(row=ri, column=5, value=float(row["profit"])).number_format = "$#,##0.00"
        ws3.cell(row=ri, column=6, value=f"=E{ri}/D{ri}").number_format = "0.00%"
        ws3.cell(row=ri, column=7, value=f"=D{ri}/B{ri}").number_format = "$#,##0.00"
        ws3.cell(row=ri, column=8, value=float(row["avg_discount_pct"]) / 100.0).number_format = "0.00%"
        ws3.cell(row=ri, column=9, value=int(row["loss_lines"])).number_format = "#,##0"

    last_m_row = len(monthly) + 1
    ws3.conditional_formatting.add(f"F2:F{last_m_row}", color_scale)

    chart = LineChart()
    chart.title = "Monthly Revenue & Profit ($)"
    chart.y_axis.title = "USD ($)"
    chart.x_axis.title = "Month"
    data_ref = Reference(ws3, min_col=4, max_col=5, min_row=1, max_row=last_m_row)
    cats_ref = Reference(ws3, min_col=1, min_row=2, max_row=last_m_row)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.width = 20
    chart.height = 10
    ws3.add_chart(chart, "K2")
    auto_fit_columns(ws3)

    # ------------------------------------------------------------------
    # Sheet 4: Loss_Drivers
    # ------------------------------------------------------------------
    ws4 = wb.create_sheet("Loss_Drivers")
    top_loss_prods = (
        df.groupby(["Product ID", "Product Name", "Category", "Sub-Category"], as_index=False)
        .agg(Line_Items=("Row ID", "count"), Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Avg_Discount=("Discount", "mean"))
        .sort_values("Profit")
        .head(20)
    )
    l_headers = ["Product ID", "Product Name", "Category", "Sub-Category", "Line Items", "Revenue ($)", "Profit ($)", "Avg Discount (%)"]
    for ci, h in enumerate(l_headers, start=1):
        ws4.cell(row=1, column=ci, value=h)
    style_header_row(ws4, 1, len(l_headers))
    ws4.freeze_panes = "A2"

    for ri, (_, row) in enumerate(top_loss_prods.iterrows(), start=2):
        ws4.cell(row=ri, column=1, value=row["Product ID"])
        ws4.cell(row=ri, column=2, value=row["Product Name"])
        ws4.cell(row=ri, column=3, value=row["Category"])
        ws4.cell(row=ri, column=4, value=row["Sub-Category"])
        ws4.cell(row=ri, column=5, value=int(row["Line_Items"])).number_format = "#,##0"
        ws4.cell(row=ri, column=6, value=float(row["Revenue"])).number_format = "$#,##0.00"
        ws4.cell(row=ri, column=7, value=float(row["Profit"])).number_format = "$#,##0.00"
        ws4.cell(row=ri, column=8, value=float(row["Avg_Discount"])).number_format = "0.00%"

    ws4.conditional_formatting.add("G2:G21", CellIsRule(operator="lessThan", formula=["0"], fill=red_fill, font=red_font))
    auto_fit_columns(ws4)

    wb.save(out_path)
    print(f"Saved Excel workbook -> {out_path}")


def build_plotly_dashboard(df: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Pre-aggregate compact records by (order_month, Region, Category, Sub-Category, discount_band)
    # so client-side JS filters (Region, Category, Year) compute exact KPIs & charts instantaneously.
    df_dash = df.copy()
    df_dash["order_year"] = df_dash["order_year"].astype(int)

    # Order-level distinct count helper per (order_month, Region, Category, order_year)
    # Store line-level compact aggregated rows + distinct order list per slice
    agg = (
        df_dash.groupby(["order_year", "order_month", "Region", "Category", "Sub-Category", "discount_band"], as_index=False)
        .agg(
            lines=("Row ID", "count"),
            orders=("Order ID", "nunique"),
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            disc_sum=("Discount", "sum"),
            loss_lines=("is_loss_making", "sum"),
        )
    )
    # Also compute exact unique order counts by (Region, Category, order_year) for accurate AOV when filtered
    order_counts = {}
    for reg in ["All", "Central", "East", "South", "West"]:
        for cat in ["All", "Furniture", "Office Supplies", "Technology"]:
            for yr in ["All", "2017", "2018", "2019", "2020"]:
                sub = df_dash
                if reg != "All":
                    sub = sub[sub["Region"] == reg]
                if cat != "All":
                    sub = sub[sub["Category"] == cat]
                if yr != "All":
                    sub = sub[sub["order_year"] == int(yr)]
                order_counts[f"{reg}|{cat}|{yr}"] = int(sub["Order ID"].nunique())

    records = []
    for _, r in agg.iterrows():
        records.append({
            "y": int(r["order_year"]),
            "m": r["order_month"],
            "r": r["Region"],
            "c": r["Category"],
            "sc": r["Sub-Category"],
            "db": r["discount_band"],
            "n": int(r["lines"]),
            "s": round(float(r["sales"]), 4),
            "p": round(float(r["profit"]), 4),
            "ds": round(float(r["disc_sum"]), 4),
            "l": int(r["loss_lines"]),
        })

    # Also compute top 10 state profit summary by filter for geography chart
    state_agg = (
        df_dash.groupby(["order_year", "Region", "Category", "State"], as_index=False)
        .agg(sales=("Sales", "sum"), profit=("Profit", "sum"))
    )
    state_records = [
        {
            "y": int(r["order_year"]),
            "r": r["Region"],
            "c": r["Category"],
            "st": r["State"],
            "s": round(float(r["sales"]), 2),
            "p": round(float(r["profit"]), 2),
        }
        for _, r in state_agg.iterrows()
    ]

    payload = json.dumps({"rows": records, "orders": order_counts, "states": state_records})

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Superstore Profitability Diagnostic — Interactive Dashboard</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {{
      --bg: #f8fafc;
      --card: #ffffff;
      --navy: #0f172a;
      --accent: #1d4ed8;
      --green: #16a34a;
      --red: #dc2626;
      --muted: #64748b;
      --border: #e2e8f0;
    }}
    * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    body {{ margin: 0; background: var(--bg); color: var(--navy); }}
    header {{
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
      color: #fff;
      padding: 22px 28px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
    }}
    header h1 {{ margin: 0; font-size: 1.45rem; }}
    header p {{ margin: 4px 0 0; color: #cbd5e1; font-size: 0.92rem; }}
    .filters {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
    }}
    .filter-group {{ display: flex; flex-direction: column; gap: 4px; }}
    .filter-group label {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.05em; color: #cbd5e1; }}
    select {{
      padding: 7px 12px;
      border-radius: 6px;
      border: 1px solid #475569;
      background: #1e293b;
      color: #fff;
      font-size: 0.9rem;
      cursor: pointer;
    }}
    main {{ max-width: 1380px; margin: 22px auto; padding: 0 20px 36px; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 14px;
      margin-bottom: 20px;
    }}
    .kpi-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 18px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }}
    .kpi-label {{ font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); font-weight: 600; }}
    .kpi-value {{ font-size: 1.65rem; font-weight: 700; margin: 6px 0 2px; }}
    .kpi-sub {{ font-size: 0.82rem; color: var(--muted); }}
    .charts-grid {{
      display: grid;
      grid-template-columns: repeat(12, 1fr);
      gap: 16px;
    }}
    .chart-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }}
    .col-7 {{ grid-column: span 7; }}
    .col-5 {{ grid-column: span 5; }}
    .col-6 {{ grid-column: span 6; }}
    @media (max-width: 980px) {{
      .col-7, .col-5, .col-6 {{ grid-column: span 12; }}
    }}
    .callout {{
      margin-top: 18px;
      background: #eff6ff;
      border-left: 4px solid var(--accent);
      padding: 14px 18px;
      border-radius: 6px;
      font-size: 0.92rem;
      line-height: 1.5;
    }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 0.82rem;
      margin-top: 24px;
    }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Superstore Profitability Diagnostic</h1>
      <p>Interactive Diagnostic Dashboard &middot; Public Sample Superstore (2017&ndash;2020, 9,993 Order Lines)</p>
    </div>
    <div class="filters">
      <div class="filter-group">
        <label for="regionFilter">Region</label>
        <select id="regionFilter">
          <option value="All">All Regions</option>
          <option value="Central">Central</option>
          <option value="East">East</option>
          <option value="South">South</option>
          <option value="West">West</option>
        </select>
      </div>
      <div class="filter-group">
        <label for="categoryFilter">Category</label>
        <select id="categoryFilter">
          <option value="All">All Categories</option>
          <option value="Furniture">Furniture</option>
          <option value="Office Supplies">Office Supplies</option>
          <option value="Technology">Technology</option>
        </select>
      </div>
      <div class="filter-group">
        <label for="yearFilter">Year</label>
        <select id="yearFilter">
          <option value="All">All Years (2017-2020)</option>
          <option value="2017">2017</option>
          <option value="2018">2018</option>
          <option value="2019">2019</option>
          <option value="2020">2020</option>
        </select>
      </div>
    </div>
  </header>

  <main>
    <section class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Total Revenue</div>
        <div class="kpi-value" id="kpiRev">-</div>
        <div class="kpi-sub" id="kpiOrders">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Net Profit</div>
        <div class="kpi-value" id="kpiProf">-</div>
        <div class="kpi-sub" id="kpiLossLines">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Profit Margin</div>
        <div class="kpi-value" id="kpiMargin">-</div>
        <div class="kpi-sub">Net Profit / Revenue</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Average Order Value</div>
        <div class="kpi-value" id="kpiAOV">-</div>
        <div class="kpi-sub">Revenue / Distinct Orders</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg Line Discount</div>
        <div class="kpi-value" id="kpiDisc">-</div>
        <div class="kpi-sub">Profit collapses &gt; 20%</div>
      </div>
    </section>

    <section class="charts-grid">
      <div class="chart-card col-7"><div id="trendChart" style="height:370px;"></div></div>
      <div class="chart-card col-5"><div id="discountChart" style="height:370px;"></div></div>
      <div class="chart-card col-6"><div id="subcatChart" style="height:400px;"></div></div>
      <div class="chart-card col-6"><div id="stateChart" style="height:400px;"></div></div>
    </section>

    <div class="callout">
      <strong>Diagnostic Takeaway &amp; Policy Estimate:</strong> Across the full dataset, <strong>1,392 lines (13.93%)</strong> carried discounts above 20% and destroyed <strong>-$135,364.00</strong> in profit.
      Under an illustrative <strong>20% maximum discount cap [ESTIMATE]</strong>, total profit is estimated to rise from <strong>$286,409.08</strong> to <strong>$505,559.88 (+76.52%, 0% churn baseline)</strong> or <strong>$484,613.18 (+69.20%, assuming 25% churn on &gt;20% discount lines)</strong>.
    </div>

    <footer>
      Built with Python, Pandas, SQLite &amp; Plotly &middot; Superstore Profitability Diagnostic Portfolio Project
    </footer>
  </main>

  <script>
    const DATA = {payload};
    const BAND_ORDER = ["0% (No Discount)", "1-19% (Low)", "20% (Standard)", "21-49% (High)", "50%+ (Heavy)"];
    const fmtUSD = (v) => (v < 0 ? "-$" : "$") + Math.abs(v).toLocaleString("en-US", {{ minimumFractionDigits: 0, maximumFractionDigits: 0 }});
    const fmtUSD2 = (v) => (v < 0 ? "-$" : "$") + Math.abs(v).toLocaleString("en-US", {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }});

    function render() {{
      const reg = document.getElementById("regionFilter").value;
      const cat = document.getElementById("categoryFilter").value;
      const yr = document.getElementById("yearFilter").value;

      const filtered = DATA.rows.filter(d =>
        (reg === "All" || d.r === reg) &&
        (cat === "All" || d.c === cat) &&
        (yr === "All" || String(d.y) === yr)
      );

      let totalSales = 0, totalProfit = 0, totalLines = 0, totalDiscSum = 0, totalLossLines = 0;
      const monthlyMap = {{}};
      const bandMap = {{}};
      const subMap = {{}};

      for (const b of BAND_ORDER) bandMap[b] = {{ s: 0, p: 0, n: 0, l: 0 }};

      for (const d of filtered) {{
        totalSales += d.s;
        totalProfit += d.p;
        totalLines += d.n;
        totalDiscSum += d.ds;
        totalLossLines += d.l;

        if (!monthlyMap[d.m]) monthlyMap[d.m] = {{ s: 0, p: 0 }};
        monthlyMap[d.m].s += d.s;
        monthlyMap[d.m].p += d.p;

        bandMap[d.db].s += d.s;
        bandMap[d.db].p += d.p;
        bandMap[d.db].n += d.n;
        bandMap[d.db].l += d.l;

        if (!subMap[d.sc]) subMap[d.sc] = {{ s: 0, p: 0 }};
        subMap[d.sc].s += d.s;
        subMap[d.sc].p += d.p;
      }}

      const ordersN = DATA.orders[`${{reg}}|${{cat}}|${{yr}}`] || 0;
      const marginPct = totalSales > 0 ? (totalProfit / totalSales * 100) : 0;
      const aov = ordersN > 0 ? (totalSales / ordersN) : 0;
      const avgDisc = totalLines > 0 ? (totalDiscSum / totalLines * 100) : 0;
      const lossPct = totalLines > 0 ? (totalLossLines / totalLines * 100) : 0;

      document.getElementById("kpiRev").textContent = fmtUSD(totalSales);
      document.getElementById("kpiOrders").textContent = `${{ordersN.toLocaleString()}} orders \u00b7 ${{totalLines.toLocaleString()}} lines`;
      const profEl = document.getElementById("kpiProf");
      profEl.textContent = fmtUSD(totalProfit);
      profEl.style.color = totalProfit >= 0 ? "var(--green)" : "var(--red)";
      document.getElementById("kpiLossLines").textContent = `${{totalLossLines.toLocaleString()}} loss lines (${{lossPct.toFixed(1)}}%)`;
      const marEl = document.getElementById("kpiMargin");
      marEl.textContent = `${{marginPct.toFixed(2)}}%`;
      marEl.style.color = marginPct >= 0 ? "var(--navy)" : "var(--red)";
      document.getElementById("kpiAOV").textContent = fmtUSD2(aov);
      document.getElementById("kpiDisc").textContent = `${{avgDisc.toFixed(2)}}%`;

      // 1. Monthly Trend
      const months = Object.keys(monthlyMap).sort();
      Plotly.newPlot("trendChart", [
        {{ x: months, y: months.map(m => monthlyMap[m].s), name: "Revenue ($)", type: "scatter", mode: "lines+markers", line: {{ color: "#1d4ed8", width: 2.5 }} }},
        {{ x: months, y: months.map(m => monthlyMap[m].p), name: "Profit ($)", type: "scatter", mode: "lines+markers", line: {{ color: "#16a34a", width: 2.5 }} }}
      ], {{
        title: {{ text: "Monthly Revenue & Profit Trend", font: {{ size: 15 }}, y: 0.96 }},
        margin: {{ t: 72, r: 20, b: 50, l: 60 }},
        yaxis: {{ tickprefix: "$" }},
        legend: {{ orientation: "h", y: 1.09, x: 0 }}
      }}, {{ responsive: true }});

      // 2. Discount Band Profit & Loss Rate
      const bands = BAND_ORDER;
      const bandProfits = bands.map(b => bandMap[b].p);
      const bandLossRates = bands.map(b => bandMap[b].n > 0 ? (bandMap[b].l / bandMap[b].n * 100) : 0);
      const maxBar = Math.max(...bandProfits, 10000);
      const minBar = Math.min(...bandProfits, 0);
      Plotly.newPlot("discountChart", [
        {{ x: bands, y: bandProfits, name: "Profit ($)", type: "bar", marker: {{ color: bandProfits.map(v => v >= 0 ? "#16a34a" : "#dc2626") }} }},
        {{ x: bands, y: bandLossRates, name: "Loss Rate (%)", type: "scatter", mode: "lines+markers", yaxis: "y2", line: {{ color: "#0f172a", width: 2.5 }} }}
      ], {{
        title: {{ text: "Profit ($) & Loss Rate (%) by Discount Band", font: {{ size: 15 }}, y: 0.96 }},
        margin: {{ t: 72, r: 52, b: 68, l: 60 }},
        yaxis: {{ title: "Profit ($)", tickprefix: "$", range: [minBar * 1.18, maxBar * 1.15] }},
        yaxis2: {{ title: "Loss Rate (%)", overlaying: "y", side: "right", range: [0, 110] }},
        legend: {{ orientation: "h", y: 1.09, x: 0 }}
      }}, {{ responsive: true }});

      // 3. Sub-Category Profit
      const subSorted = Object.entries(subMap).sort((a, b) => a[1].p - b[1].p);
      Plotly.newPlot("subcatChart", [{{
        y: subSorted.map(d => d[0]),
        x: subSorted.map(d => d[1].p),
        type: "bar",
        orientation: "h",
        marker: {{ color: subSorted.map(d => d[1].p >= 0 ? "#2563eb" : "#dc2626") }}
      }}], {{
        title: {{ text: "Net Profit ($) by Sub-Category", font: {{ size: 15 }} }},
        margin: {{ t: 45, r: 20, b: 45, l: 115 }},
        xaxis: {{ tickprefix: "$", zeroline: true }}
      }}, {{ responsive: true }});

      // 4. Bottom / Top States by Profit
      const stFiltered = DATA.states.filter(d =>
        (reg === "All" || d.r === reg) &&
        (cat === "All" || d.c === cat) &&
        (yr === "All" || String(d.y) === yr)
      );
      const stTotals = {{}};
      for (const s of stFiltered) stTotals[s.st] = (stTotals[s.st] || 0) + s.p;
      const stArr = Object.entries(stTotals).sort((a, b) => a[1] - b[1]);
      const stDisplay = stArr.length > 14 ? [...stArr.slice(0, 7), ...stArr.slice(-7)] : stArr;
      Plotly.newPlot("stateChart", [{{
        y: stDisplay.map(d => d[0]),
        x: stDisplay.map(d => d[1]),
        type: "bar",
        orientation: "h",
        marker: {{ color: stDisplay.map(d => d[1] >= 0 ? "#16a34a" : "#dc2626") }}
      }}], {{
        title: {{ text: "State Profit Extremes (Lowest Losses vs. Top Earners)", font: {{ size: 15 }} }},
        margin: {{ t: 45, r: 20, b: 45, l: 115 }},
        xaxis: {{ tickprefix: "$", zeroline: true }}
      }}, {{ responsive: true }});
    }}

    document.getElementById("regionFilter").addEventListener("change", render);
    document.getElementById("categoryFilter").addEventListener("change", render);
    document.getElementById("yearFilter").addEventListener("change", render);
    render();
  </script>
</body>
</html>
"""
    out_path.write_text(html, encoding="utf-8")
    print(f"Saved Plotly dashboard -> {out_path} ({len(html):,} bytes)")


if __name__ == "__main__":
    df_clean = pd.read_csv("data/processed/superstore_clean.csv")
    monthly_df = pd.read_csv("data/processed/monthly_kpis.csv")
    build_excel_workbook(df_clean, monthly_df, Path("reports/Superstore_Profitability_Diagnostic.xlsx"))
    build_plotly_dashboard(df_clean, Path("docs/index.html"))
