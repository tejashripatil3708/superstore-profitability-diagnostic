# Superstore Profitability Diagnostic

**Business Question:** *Where is the retail business losing profit, why is margin collapsing, and what should management do?*

An end-to-end data analytics portfolio project combining **Python (Pandas, SciPy, scikit-learn, Matplotlib/Seaborn, Plotly)**, **normalized SQLite ETL & query optimization**, **Excel executive reporting**, and an **interactive GitHub Pages dashboard**. Every metric below comes directly from executed notebooks and verified SQLite-to-Pandas reconciliation.

- **Interactive Dashboard (GitHub Pages):** `https://tejashripatil3708.github.io/superstore-profitability-diagnostic/` *(live once published & Pages enabled)*
- **Executive Memo:** [EXECUTIVE_SUMMARY.md](EXECUTIVE_SUMMARY.md)
- **SQL Queries & Optimization:** [queries.sql](queries.sql) | [Query Optimization Report](reports/query_optimization_report.txt)
- **Data Dictionary:** [DATA_DICTIONARY.md](DATA_DICTIONARY.md)
- **Excel Workbook:** [Superstore_Profitability_Diagnostic.xlsx](reports/Superstore_Profitability_Diagnostic.xlsx)

---

## 1. Architecture & Analytical Workflow

```mermaid
flowchart LR
    A["Raw CSV (9,994 x 21)"] --> B["01_cleaning.ipynb (Deduplicate, IQR Audit, Features, Assertions)"]
    B --> C["superstore_clean.csv (9,993 x 32)"]
    C --> D["etl.py (Normalize & Merge 4 Tables -> SQLite + Covering Indexes)"]
    D --> E["queries.sql (8 Queries + Reconciliation + EXPLAIN QUERY PLAN)"]
    C --> F["02_eda_diagnostics.ipynb (KPIs, Pareto, Root-Cause, Welch t-tests)"]
    F --> G["03_segmentation_forecast_ml.ipynb (RFM, Cohorts, Forecast, Policy Cap, ML)"]
    F --> H["build_deliverables.py"]
    G --> H
    H --> I["Excel Workbook (.xlsx)"]
    H --> J["Plotly HTML Dashboard (docs/index.html)"]
```

---

## 2. Dataset Source
- **Source:** Public Tableau **Sample - Superstore** retail dataset (`data/raw/Sample - Superstore.csv`, `9,994` raw rows × `21` columns, `2017-01-03` to `2020-12-30`), downloaded directly without login from a public GitHub mirror (`bernardkilonzo-rigor/dataviz`).
- **Cleaning Summary (`01_cleaning.ipynb`):**
  - Removed **1 exact business duplicate** (`Row ID = 3407`, `Order ID = US-2017-150119`), leaving **9,993 unique order lines**.
  - Standardized **11 missing `Postal Code` values** (all in Burlington, Vermont) as `"UNKNOWN"` without inventing ZIP codes.
  - Flagged **IQR outliers** (`1,167` Sales lines > `$498.93`; `1,881` Profit lines outside `[-$39.72, +$70.81]`) while retaining them so large loss events remain visible.
  - Passed all **9 validation assertions** and reconciled SQLite joins 100% against Pandas.

---

## 3. Verified Results Summary

| Metric / Finding | Observed Value | Method / Notes |
|---|---|---|
| **Total Revenue / Net Profit** | **$2,296,919.49** / **$286,409.08** | Exact across `9,993` cleaned lines (`5,009` orders, `793` customers) |
| **Overall Margin / AOV / Avg Discount** | **12.47%** / **$458.56** / **15.62%** | `Profit / Sales`; `Sales / Distinct Orders`; mean line discount |
| **Loss-Making Lines & Orders** | **1,870 lines (18.71%)** / **1,022 orders (20.40%)** | Destroyed **-$156,119.23** in gross profit |
| **Root Cause (>20% Discount Band)** | **-$135,364.00** profit across `1,392` lines (`13.93%`) | `21–49%` band: `90.43%` loss rate; `50%+` band: `100.00%` loss rate |
| **Discount vs. Margin Correlation** | **Pearson *r* = -0.8645** (*p* < 0.001) | Spearman *rho* = `-0.6450` |
| **Welch *t*-test (No Discount vs. Discounted)** | **+$66.90 vs. -$6.66/line** (*t* = `15.74`, *p* = `4.45e-55`) | Statistically significant profit collapse under discounting |
| **Welch *t*-test (Central vs. West Region)** | **+$17.09 vs. +$33.85/line** (*t* = `-2.47`, *p* = `0.0136`) | Central avg discount `24.04%` (`7.92%` margin) vs. West `10.93%` (`14.94%`) |
| **Loss-Making Sub-Categories** | **Tables (-$17,725.48)**, **Bookcases (-$3,472.56)**, **Supplies (-$1,189.10)** | Tables suffer `63.64%` loss rate at `26.13%` avg discount |
| **Pareto Concentration** | **Top 20% customers = 81.66% profit** | Top 20% products = `103.88%` of net profit |
| **SQLite Query Optimization** | **910.00 ms → 113.41 ms** (100 runs, **8.0× faster**) | `SCAN o` replaced by 4 covering-index `SEARCH` operations |
| **Loss Classifier (LogReg vs. Random Forest)** | **LogReg F1 = 0.8473 (AUC 0.9846)** vs. **RF F1 = 0.8455 (Recall 0.8048)** | 80/20 split + 5-fold CV; `Discount` (`54.02%`) top RF feature |
| **3-Month Sales Forecast `[ESTIMATE]`** | **Jan–Mar 2021: $69.97k–$71.77k** (OLS) / **$91.91k–$98.54k** (MA-3) | Linear trend (`$26,640.60 + $902.63*t`) & 3-month moving avg |
| **20% Discount Cap Impact `[ESTIMATE]`** | **+$219,150.80 (+76.52%)** baseline / **+$198,204.10 (+69.20%)** conservative | Formula: `List_Price*(1-min(d,0.20)) - Cost`; conservative = 25% churn on >20% lines |

---

## 4. Interactive Dashboard & Diagnostic Visuals

### Interactive Plotly Dashboard (`docs/index.html`)
Filterable by **Region**, **Category**, and **Year**, updating 5 KPI cards and 4 diagnostic charts live:

![Interactive Plotly Dashboard Overview](assets/screenshots/dashboard_overview.png)

### Key Diagnostic Charts (Matplotlib & Seaborn)

| Discount Collapse & Root Cause | Region × Category Margin & Sub-Category Profit |
|---|---|
| ![Discount Root Cause](assets/charts/04_discount_profit_root_cause.png) | ![Category & Region Profit](assets/charts/03_category_region_profit.png) |

| RFM Segments & Quarterly Cohort Retention | Loss Classifier Confusion Matrices & Feature Importance |
|---|---|
| ![RFM and Cohort Heatmap](assets/charts/06_rfm_and_cohort_heatmap.png) | ![Model Comparison](assets/charts/08_model_comparison_cm_fi.png) |

---

## 5. How to Reproduce Locally

```powershell
# 1. Create virtual environment and install dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pandas numpy scipy matplotlib seaborn plotly openpyxl scikit-learn jupyter nbclient

# 2. Run ETL pipeline (creates cleaned CSV, normalized SQLite DB, indexes, and EXPLAIN QUERY PLAN report)
.\.venv\Scripts\python.exe etl.py

# 3. Execute notebooks (or open in Jupyter / VS Code)
jupyter nbconvert --to notebook --execute --inplace 01_cleaning.ipynb
jupyter nbconvert --to notebook --execute --inplace 02_eda_diagnostics.ipynb
jupyter nbconvert --to notebook --execute --inplace 03_segmentation_forecast_ml.ipynb

# 4. Generate Excel workbook and GitHub Pages Plotly dashboard
.\.venv\Scripts\python.exe build_deliverables.py
```

---

## 6. Repository Structure

```text
├── 01_cleaning.ipynb                  # Data audit (before/after IQR), cleaning, features, assertions
├── 02_eda_diagnostics.ipynb           # KPIs, Pareto, root-cause diagnostics, Welch t-tests, charts
├── 03_segmentation_forecast_ml.ipynb  # RFM, cohorts, 3M forecast, discount-cap case, ML classifiers
├── etl.py                             # Normalized SQLite ETL, row logging, covering index benchmark
├── queries.sql                        # 8 analytical SQL queries + Pandas reconciliation + EXPLAIN PLAN
├── build_deliverables.py              # Builds Excel workbook (.xlsx) & Plotly dashboard (docs/index.html)
├── DATA_DICTIONARY.md                 # Schema & feature definitions
├── EXECUTIVE_SUMMARY.md               # One-page memo to Regional Sales Manager
├── RESUME_NUMBERS.md                  # Verified metrics & 6 resume-ready bullets
├── CHANGELOG.md                       # Iterative project changelog
├── data/raw/Sample - Superstore.csv   # Public retail dataset
├── data/processed/                    # Cleaned CSV, monthly KPIs, RFM, 3M forecast
├── docs/index.html                    # GitHub Pages interactive Plotly dashboard
├── reports/                           # Excel workbook & EXPLAIN QUERY PLAN benchmark report
└── assets/                            # Matplotlib/Seaborn charts & dashboard screenshot
```
