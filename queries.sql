-- ============================================================================
-- Superstore Profitability Diagnostic — SQLite Analytical Queries (queries.sql)
-- Database: data/processed/superstore.db (populated by etl.py)
-- Covers: CTEs, Window Functions (RANK, Running Total, LAG), INNER & LEFT JOIN,
--         GROUP BY + HAVING, CASE WHEN, Subquery, Pandas Reconciliation,
--         and EXPLAIN QUERY PLAN Query Optimization.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 1: CTEs — Category & Sub-Category Profitability KPIs
-- Business purpose: Pinpoint which product categories and sub-categories are
-- generating revenue vs. destroying net profit.
-- ----------------------------------------------------------------------------
WITH line_kpis AS (
    SELECT
        p.category,
        p.sub_category,
        ol.order_id,
        ol.sales,
        ol.profit,
        ol.discount,
        ol.is_loss_making
    FROM order_lines ol
    INNER JOIN products p ON ol.product_id = p.product_id
),
agg_kpis AS (
    SELECT
        category,
        sub_category,
        COUNT(*) AS line_items,
        COUNT(DISTINCT order_id) AS orders,
        ROUND(SUM(sales), 2) AS total_revenue,
        ROUND(SUM(profit), 2) AS total_profit,
        ROUND(SUM(profit) * 100.0 / SUM(sales), 2) AS profit_margin_pct,
        ROUND(AVG(discount) * 100.0, 2) AS avg_discount_pct,
        ROUND(SUM(is_loss_making) * 100.0 / COUNT(*), 2) AS loss_line_pct
    FROM line_kpis
    GROUP BY category, sub_category
)
SELECT *
FROM agg_kpis
ORDER BY total_profit ASC;


-- ----------------------------------------------------------------------------
-- QUERY 2: Window Functions — Monthly Trend, Running Profit, MoM Growth (LAG) & RANK
-- Business purpose: Track monthly revenue/profit momentum, cumulative profit
-- trajectory, month-over-month growth, and best/worst months.
-- ----------------------------------------------------------------------------
WITH monthly AS (
    SELECT
        o.order_month,
        COUNT(DISTINCT o.order_id) AS order_count,
        ROUND(SUM(ol.sales), 2) AS monthly_revenue,
        ROUND(SUM(ol.profit), 2) AS monthly_profit
    FROM order_lines ol
    INNER JOIN orders o ON ol.order_id = o.order_id
    GROUP BY o.order_month
)
SELECT
    order_month,
    order_count,
    monthly_revenue,
    monthly_profit,
    ROUND(SUM(monthly_profit) OVER (ORDER BY order_month), 2) AS running_total_profit,
    ROUND(
        (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY order_month)) * 100.0
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY order_month), 0),
        2
    ) AS mom_revenue_growth_pct,
    RANK() OVER (ORDER BY monthly_profit DESC) AS profit_month_rank
FROM monthly
ORDER BY order_month;


-- ----------------------------------------------------------------------------
-- QUERY 3: Multi-Table INNER JOIN — Region x Category x Segment Diagnostic
-- Business purpose: Combine normalized orders, customers, products, and
-- order_lines tables to locate where regional margin leaks concentrate.
-- ----------------------------------------------------------------------------
SELECT
    o.region,
    p.category,
    c.segment,
    COUNT(*) AS line_items,
    ROUND(SUM(ol.sales), 2) AS revenue,
    ROUND(SUM(ol.profit), 2) AS profit,
    ROUND(SUM(ol.profit) * 100.0 / SUM(ol.sales), 2) AS margin_pct,
    ROUND(AVG(ol.discount) * 100.0, 2) AS avg_discount_pct
FROM order_lines ol
INNER JOIN orders o ON ol.order_id = o.order_id
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN products p ON ol.product_id = p.product_id
GROUP BY o.region, p.category, c.segment
ORDER BY margin_pct ASC;


-- ----------------------------------------------------------------------------
-- QUERY 4: LEFT JOIN — Product Loss Exposure Audit (All 1,862 Products Retained)
-- Business purpose: Keep every product in the catalog via LEFT JOIN and attach
-- only loss-making order lines (profit < 0) to measure what share of SKUs suffer losses.
-- ----------------------------------------------------------------------------
WITH loss_lines AS (
    SELECT
        product_id,
        COUNT(*) AS loss_count,
        ROUND(SUM(profit), 2) AS total_loss_dollars
    FROM order_lines
    WHERE profit < 0
    GROUP BY product_id
)
SELECT
    p.product_id,
    p.category,
    p.sub_category,
    p.product_name,
    COALESCE(ll.loss_count, 0) AS loss_order_lines,
    COALESCE(ll.total_loss_dollars, 0.0) AS gross_loss_dollars
FROM products p
LEFT JOIN loss_lines ll ON p.product_id = ll.product_id
ORDER BY gross_loss_dollars ASC
LIMIT 20;


-- ----------------------------------------------------------------------------
-- QUERY 5: GROUP BY with HAVING — High-Volume Low-Margin States
-- Business purpose: Filter to states with meaningful volume (>= 50 order lines)
-- where profit margin is below 5% or negative, avoiding tiny-sample noise.
-- ----------------------------------------------------------------------------
SELECT
    o.state,
    o.region,
    COUNT(*) AS line_items,
    ROUND(SUM(ol.sales), 2) AS revenue,
    ROUND(SUM(ol.profit), 2) AS profit,
    ROUND(SUM(ol.profit) * 100.0 / SUM(ol.sales), 2) AS margin_pct,
    ROUND(AVG(ol.discount) * 100.0, 2) AS avg_discount_pct
FROM order_lines ol
INNER JOIN orders o ON ol.order_id = o.order_id
GROUP BY o.state, o.region
HAVING COUNT(*) >= 50
   AND (SUM(ol.profit) * 1.0 / SUM(ol.sales)) < 0.05
ORDER BY profit ASC;


-- ----------------------------------------------------------------------------
-- QUERY 6: CASE WHEN — Discount Tier Profit Collapse
-- Business purpose: Bucket discount levels directly in SQL to verify the
-- margin inflection point where discounting turns orders unprofitable.
-- ----------------------------------------------------------------------------
SELECT
    CASE
        WHEN ol.discount = 0 THEN '0% (No Discount)'
        WHEN ol.discount < 0.20 THEN '1-19% (Low)'
        WHEN ol.discount = 0.20 THEN '20% (Standard)'
        WHEN ol.discount < 0.50 THEN '21-49% (High)'
        ELSE '50%+ (Heavy)'
    END AS discount_tier,
    COUNT(*) AS line_items,
    ROUND(SUM(ol.sales), 2) AS total_revenue,
    ROUND(SUM(ol.profit), 2) AS total_profit,
    ROUND(SUM(ol.profit) * 100.0 / SUM(ol.sales), 2) AS margin_pct,
    ROUND(AVG(ol.profit), 2) AS avg_profit_per_line,
    ROUND(SUM(ol.is_loss_making) * 100.0 / COUNT(*), 2) AS loss_rate_pct
FROM order_lines ol
GROUP BY discount_tier
ORDER BY MIN(ol.discount);


-- ----------------------------------------------------------------------------
-- QUERY 7: Subquery — Orders with Loss Worse Than Average Loss-Making Order
-- Business purpose: Isolate extreme profit-bleeding orders whose order-level loss
-- exceeds the average loss of all unprofitable orders.
-- ----------------------------------------------------------------------------
SELECT
    o.order_id,
    o.order_date,
    o.region,
    o.state,
    ROUND(SUM(ol.sales), 2) AS order_sales,
    ROUND(SUM(ol.profit), 2) AS order_profit,
    ROUND(AVG(ol.discount) * 100.0, 2) AS avg_discount_pct
FROM order_lines ol
INNER JOIN orders o ON ol.order_id = o.order_id
GROUP BY o.order_id, o.order_date, o.region, o.state
HAVING SUM(ol.profit) < (
    SELECT AVG(order_profit)
    FROM (
        SELECT SUM(profit) AS order_profit
        FROM order_lines
        GROUP BY order_id
        HAVING SUM(profit) < 0
    )
)
ORDER BY order_profit ASC
LIMIT 15;


-- ----------------------------------------------------------------------------
-- QUERY 8: Data Validation — Reconcile Normalized SQL Totals Against Pandas
-- Business purpose: Ensure zero drift or fan-out between normalized SQLite
-- joins and the Pandas cleaned CSV before downstream reporting.
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT o.order_id) AS unique_orders,
    COUNT(DISTINCT o.customer_id) AS unique_customers,
    COUNT(DISTINCT ol.product_id) AS unique_products,
    ROUND(SUM(ol.sales), 4) AS total_revenue,
    ROUND(SUM(ol.profit), 4) AS total_profit,
    ROUND(SUM(ol.profit) / SUM(ol.sales), 6) AS overall_margin_ratio,
    ROUND(AVG(ol.discount), 6) AS avg_discount_ratio,
    SUM(ol.is_loss_making) AS loss_making_lines
FROM order_lines ol
INNER JOIN orders o ON ol.order_id = o.order_id
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN products p ON ol.product_id = p.product_id;


-- ----------------------------------------------------------------------------
-- STEP 19 REFERENCE: Query Optimization Check (EXPLAIN QUERY PLAN)
-- Run via etl.py before & after creating covering indexes on orders, customers,
-- products, and order_lines (reduced 100-run latency from 910.00 ms to 113.41 ms).
-- ----------------------------------------------------------------------------
EXPLAIN QUERY PLAN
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
