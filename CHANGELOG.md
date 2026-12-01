# Changelog — Superstore Profitability Diagnostic

All notable milestones and technical improvements in this portfolio project are tracked below.

## [1.4.0] — Executive Reporting & Portfolio Packaging
- Added `EXECUTIVE_SUMMARY.md` addressed to the Regional Sales Manager with quantified findings, 3 prioritized actions, and risk mitigations.
- Added visual `README.md` with architecture Mermaid diagram, verified metrics table, embedded Matplotlib charts, live Plotly dashboard screenshot, and reproducible run instructions.
- Added `RESUME_NUMBERS.md` containing interview-ready metrics and 6 resume bullets strictly grounded in executed notebook outputs.

## [1.3.0] — Interactive Dashboard & Executive Excel Workbook
- Built `build_deliverables.py` to generate:
  - `reports/Superstore_Profitability_Diagnostic.xlsx` with 4 formatted sheets (`Executive_KPIs`, `Pivot_Region_Category`, `Monthly_KPIs`, `Loss_Drivers`), dynamic Excel formulas, conditional formatting, and an embedded monthly trend chart.
  - `docs/index.html` interactive Plotly.js dashboard for GitHub Pages with Region, Category, and Year filters, 5 live KPI cards, and 4 synchronized charts.
- Polished Plotly title/legend spacing and y-axis headroom after inspecting rendered screenshot (`assets/screenshots/dashboard_overview.png`).

## [1.2.0] — Segmentation, Forecasting, Policy Simulation & ML Classifier
- Built and executed `03_segmentation_forecast_ml.ipynb`:
  - Quintile RFM segmentation (`793` customers across 5 segments) and quarterly cohort retention heatmap.
  - 3-month forward sales forecast (`2021-01` to `2021-03`) using OLS linear trend and 3-month trailing moving average (labelled `[ESTIMATE]`).
  - Discount-cap (`<= 20%`) profit simulation with 0% and 25% churn sensitivity scenarios (labelled `[ESTIMATE]`).
  - Stratified 80/20 + 5-fold CV comparison of Logistic Regression (`0.8473` test F1) vs. Random Forest (`0.8455` test F1, `0.8048` test recall).

## [1.1.0] — SQLite ETL Pipeline, Query Optimization & EDA Diagnostics
- Built `etl.py` normalizing cleaned transactions into `customers`, `products`, `orders`, `order_lines`, and merged `superstore_clean` tables with row-count logging.
- Added 7 covering/lookup indexes and `ANALYZE` in SQLite, cutting 100-run multi-join benchmark latency from `910.00 ms` (`SCAN o` + automatic indexes) to `113.41 ms` (`SEARCH ... USING COVERING INDEX`).
- Authored `queries.sql` (8 analytical queries + SQL-vs-Pandas reconciliation + `EXPLAIN QUERY PLAN`) and executed `02_eda_diagnostics.ipynb` (KPIs, Pareto, discount root-cause, Welch's *t*-tests, and Matplotlib/Seaborn charts).

## [1.0.0] — Raw Data Ingestion, Quality Audit & Feature Engineering
- Downloaded real public `Sample - Superstore.csv` (`9,994` rows × `21` columns).
- Built and executed `01_cleaning.ipynb` (`9,993` cleaned rows × `32` columns after removing 1 exact duplicate, standardizing 11 missing Burlington VT postal codes as `"UNKNOWN"`, flagging IQR outliers, engineering features, and passing 9 `assert` checks).
- Documented all raw, engineered, and SQLite schema fields in `DATA_DICTIONARY.md`.
