# Resume Numbers & Interview Cheat Sheet — Superstore Profitability Diagnostic

> **Strict Verification:** Every single number below was observed directly in executed outputs from `01_cleaning.ipynb`, `02_eda_diagnostics.ipynb`, `03_segmentation_forecast_ml.ipynb`, `etl.py`, and `queries.sql`. Estimates are explicitly marked `[ESTIMATE]`.

---

## 1. Project & Portfolio Links
- **GitHub Repository:** `https://github.com/tejashripatil3708/superstore-profitability-diagnostic` *(pending remote repo creation & push — see Step 14 publish instructions)*
- **Interactive Dashboard (GitHub Pages):** `https://tejashripatil3708.github.io/superstore-profitability-diagnostic/` *(active once Pages is enabled on `main` -> `/docs`)*
- **Local Dashboard Preview:** `docs/index.html`
- **Excel Deliverable:** `reports/Superstore_Profitability_Diagnostic.xlsx`

---

## 2. Verified Key Numbers

### Data Quality & ETL (`01_cleaning.ipynb` & `etl.py`)
- **Raw shape:** `9,994` rows × `21` columns (`2017-01-03` to `2020-12-30` order dates)
- **Cleaned shape:** `9,993` rows × `32` columns (after feature engineering)
- **Duplicates:** `0` full row duplicates; **`1` exact business-row duplicate** removed (`Row ID = 3407`, `Order ID = US-2017-150119`); `7` remaining `(Order ID, Product ID)` pairs verified as valid split-quantity lines; **`0` exact duplicates after cleaning**
- **Missing values:** **`11` missing `Postal Code` cells before cleaning** (all in Burlington, Vermont), standardized to `"UNKNOWN"`; **`0` missing cells remaining after cleaning**
- **IQR Outliers (retained & flagged via `is_sales_outlier` / `is_profit_outlier`):**
  - `Sales` (`Q1 = $17.28`, `Q3 = $209.94`, `IQR = $192.66`, upper bound `$498.93`): **`1,167` outliers (`11.68%`)**, range `$0.4440` to `$22,638.4800`
  - `Profit` (before: `Q1 = $1.7288`, `Q3 = $29.3640`; after: `Q1 = $1.7310`, `Q3 = $29.3640`, bounds `-$39.7185` to `+$70.8135`): **`1,881` outliers (`18.82%`)**, range `-$6,599.9780` to `+$8,399.9760`
  - `Discount` (`Q1 = 0.00`, `Q3 = 0.20`, upper bound `0.50`): **`856` outliers (`8.57%`)**, range `0.00` to `0.80`
  - `Quantity` (`Q1 = 2.0`, `Q3 = 5.0`, upper bound `9.5`): **`170` outliers (`1.70%`)**, range `1` to `14`
- **Validation Assertions:** `9 / 9` passed (positive sales, valid dates, `Ship Date >= Order Date`, unique `Row ID`, zero nulls, SQLite-to-Pandas totals reconciled 100%)
- **Normalized SQLite Tables:** `customers` (`793`), `products` (`1,862`), `orders` (`5,009`), `order_lines` (`9,993`), `superstore_clean` (`9,993`)
- **Query Optimization (`EXPLAIN QUERY PLAN`, 100 runs):** `910.00 ms` (`SCAN o` + 3 auto indexes) → **`113.41 ms`** (`4` covering-index `SEARCH` steps), an **8.0× speedup** (`87.5%` reduction)

### Core Business KPIs (`02_eda_diagnostics.ipynb`)
- **Total Revenue:** `$2,296,919.49` (`$2,296,919.4883`)
- **Total Net Profit:** `$286,409.08` (`$286,409.0805`)
- **Overall Profit Margin:** `12.47%`
- **Distinct Orders:** `5,009` | **Distinct Customers:** `793` | **Distinct Product IDs:** `1,862` (`1,894` SKU-name combinations)
- **Average Order Value (AOV):** `$458.56`
- **Average Line Discount Rate:** `15.62%`
- **Loss-Making Order Lines:** `1,870` of `9,993` (**`18.71%`**), destroying **`-$156,119.23`** in gross profit
- **Loss-Making Orders (order level):** `1,022` of `5,009` (**`20.40%`**)

### Root Cause, Statistics & Pareto (`02_eda_diagnostics.ipynb`)
- **Discount vs. Profit Margin Correlation:** Pearson `r = -0.8645` (`p < 1e-300`), Spearman `rho = -0.6450`
- **Discount vs. Profit ($) Correlation:** Pearson `r = -0.2195` (`p = 2.81e-109`), Spearman `rho = -0.5432`
- **Discount Band Collapse:**
  - `0%` (`4,798` lines): `+$320,987.60` profit, `29.51%` weighted margin, **`0.00%` loss rate**
  - `1–19%` (`146` lines): `+$10,448.17` profit, `12.75%` weighted margin, `14.38%` loss rate
  - `20%` (`3,657` lines): `+$90,337.31` profit, `11.82%` weighted margin, `13.73%` loss rate
  - `21–49%` (`470` lines): **`-$38,298.52`** profit, `-16.00%` weighted margin, **`90.43%` loss rate**
  - `50%+` (`922` lines): **`-$97,065.48`** profit, `-78.82%` weighted margin, **`100.00%` loss rate**
  - Combined `>20%` discounts (`1,392` lines = `13.93%`): **`-$135,364.00`** net profit destroyed
- **Welch's *t*-test 1 (No Discount vs. Discounted Lines):** `+$66.90` vs. `-$6.66` mean profit per line, **`t = 15.7367`, `p = 4.4474e-55`** (Mann-Whitney `p < 1e-300`)
- **Welch's *t*-test 2 (Central vs. West Region):** `+$17.09` (`24.04%` avg discount, `7.92%` margin) vs. `+$33.85` (`10.93%` avg discount, `14.94%` margin), **`t = -2.4695`, `p = 1.3577e-02`** (Mann-Whitney `p = 5.4517e-50`)
- **Top Loss Sub-Categories:** `Tables` (`-$17,725.48`, `63.64%` loss lines), `Bookcases` (`-$3,472.56`, `47.81%`), `Supplies` (`-$1,189.10`, `17.37%`)
- **Top Profit Sub-Categories:** `Copiers` (`+$55,617.82`, `37.20%` margin), `Phones` (`+$44,515.73`), `Accessories` (`+$41,936.64`)
- **Top Loss States:** `Texas` (`-$25,729.36`), `Ohio` (`-$16,959.32`), `Pennsylvania` (`-$15,559.96`), `Illinois` (`-$12,607.89`)
- **Pareto Concentration:** Top 20% of customers (`159` of `793`) = **`81.66%`** of net profit; Top 20% of products (`379` of `1,894`) = **`103.88%`** of net profit

### Segmentation, Forecast, Policy Simulation & Predictive Model (`03_segmentation_forecast_ml.ipynb`)
- **RFM Segments:** `At Risk` (`145` customers, `$78,371.56` profit, `15.86%` margin, `221.2` days avg recency), `Loyal Customers` (`225`, `$74,238.92`), `Champions` (`106`, `$67,795.92`), `Hibernating / Low-Engagement` (`228`, `$41,794.83`), `Recent / Potential` (`89`, `$24,207.85`)
- **3-Month Sales Forecast `[ESTIMATE]` (`2021-01` to `2021-03`):**
  - OLS Linear Trend (`$26,640.60 + $902.63 * t`): `$69,967.01`, `$70,869.65`, `$71,772.28`
  - 3-Month Moving Average: `$93,351.36`, `$98,542.83`, `$91,907.84`
- **20% Discount Cap Policy `[ESTIMATE]`:**
  - `0%` churn baseline: **`$505,559.88`** total profit (**`+$219,150.80` / `+76.52%`**)
  - `25%` churn on `>20%` discount lines: **`$484,613.18`** total profit (**`+$198,204.10` / `+69.20%`**)
- **Predictive Classifier (80/20 stratified split, `n_test = 1,999`, 5-fold CV):**
  - **Logistic Regression:** CV F1 `0.8307` (ROC-AUC `0.9844`); Test Precision **`91.87%`**, Recall **`78.61%`**, F1 **`0.8473`**, ROC-AUC **`0.9846`**, Confusion Matrix `[[1599, 26], [80, 294]]`
  - **Random Forest:** CV F1 `0.8330` (ROC-AUC `0.9820`); Test Precision **`89.05%`**, Recall **`80.48%`**, F1 **`0.8455`**, ROC-AUC **`0.9821`**, Confusion Matrix `[[1588, 37], [73, 301]]`
  - **Top Random Forest Feature Importances:** `Discount` (`0.5402`), `sales_zscore` (`0.1000`), `customer_tenure_days` (`0.0619`), `Quantity` (`0.0414`), `ship_days` (`0.0293`)

---

## 3. Six Resume-Ready Bullet Drafts

1. **Profitability Root-Cause & Statistical Analysis:** Diagnosed `$156.1K` in gross losses across `9,993` Superstore order lines (`$2.30M` revenue, `12.47%` margin) using Python, SciPy, and SQLite; proved heavy discounting (`>20%`) destroyed `$135.4K` with a `90.4%–100%` loss rate (`Pearson r = -0.86`, Welch *t*-test `p = 4.45e-55`).
2. **Discount Policy Business Case:** Modeled a `20%` line-item discount cap across `1,392` over-discounted transactions, estimating `+$198.2K` to `+$219.2K` (`+69.2%` to `+76.5%`) in recoverable profit under `25%` and `0%` churn sensitivity scenarios.
3. **ETL Pipeline & SQL Query Optimization:** Built an automated Python-to-SQLite ETL pipeline normalizing `9,993` lines across 4 relational tables (`orders`, `customers`, `products`, `order_lines`) with `100%` Pandas reconciliation, and added 7 covering indexes that cut 100-run multi-join query latency by `87.5%` (`910 ms` to `113 ms` via `EXPLAIN QUERY PLAN`).
4. **Predictive Loss-Risk Modeling:** Engineered domain features (`profit_margin`, `discount_band`, `customer_tenure_days`, standardized `sales_zscore`) and evaluated Logistic Regression vs. Random Forest with 5-fold CV (`0.8473` test F1, `91.87%` precision, `0.9846` ROC-AUC) to flag high-risk quotes prior to checkout.
5. **Customer Segmentation & Forecasting:** Executed quintile RFM segmentation (`793` customers; top `20%` driving `81.7%` of profit, identifying `145` At Risk accounts worth `$78.4K` profit), quarterly cohort retention heatmaps, and 3-month sales forecasts (`OLS` & `3M MA`).
6. **Executive BI & Stakeholder Reporting:** Delivered an interactive Plotly HTML dashboard (GitHub Pages) with dynamic Region/Category/Year filtering, a 4-tab conditional-formatted Excel workbook, and a one-page executive memo to regional sales leadership.
