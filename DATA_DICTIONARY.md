# Data Dictionary — Superstore Profitability Diagnostic

**Source Dataset:** Public Tableau `Sample - Superstore.csv` (`9,994` raw rows × `21` columns; `9,993` cleaned rows × `32` columns after removing 1 exact duplicate business row `Row ID = 3407`).  
**Date Range:** Order Dates `2017-01-03` to `2020-12-30`; Ship Dates `2017-01-07` to `2021-01-05`.

---

## 1. Raw & Cleaned Core Columns (`data/processed/superstore_clean.csv`)

| Column Name | Data Type | Source / Rule | Description |
|---|---|---|---|
| `Row ID` | `int64` | Raw | Unique surrogate order-line primary key (`1` to `9994`, excluding removed duplicate `3407`). |
| `Order ID` | `string` | Raw | Unique customer order identifier (e.g., `CA-2019-152156`). One order can contain multiple product lines. |
| `Order Date` | `datetime` | Raw (`%d/%m/%Y`) | Calendar date the order was placed. |
| `Ship Date` | `datetime` | Raw (`%d/%m/%Y`) | Calendar date the order shipped (`Ship Date >= Order Date` verified). |
| `Ship Mode` | `string` | Raw | Shipping service tier (`Standard Class`, `Second Class`, `First Class`, `Same Day`). |
| `Customer ID` | `string` | Raw | Unique customer identifier (`793` unique customers). |
| `Customer Name` | `string` | Raw | Customer full name (1-to-1 with `Customer ID`). |
| `Segment` | `string` | Raw | Market segment (`Consumer`, `Corporate`, `Home Office`). |
| `Country/Region` | `string` | Raw | Country (`United States` across all rows). |
| `City` | `string` | Raw | Destination city. |
| `State` | `string` | Raw | Destination U.S. state. |
| `Postal Code` | `string` | Cleaned | 5-digit zero-padded ZIP code; 11 missing Burlington, VT rows set to `"UNKNOWN"` without inventing data. |
| `Region` | `string` | Raw | Sales territory (`West`, `East`, `Central`, `South`). |
| `Product ID` | `string` | Raw | SKU identifier (`1,862` unique IDs). |
| `Category` | `string` | Raw | Top-level product category (`Furniture`, `Office Supplies`, `Technology`). |
| `Sub-Category` | `string` | Raw | Product sub-category (`17` sub-categories, e.g., `Tables`, `Chairs`, `Binders`, `Phones`). |
| `Product Name` | `string` | Raw | Product description. |
| `Sales` | `float64` | Raw | Line-item revenue in USD (`> 0`). |
| `Quantity` | `int64` | Raw | Units sold on the line item (`1` to `14`). |
| `Discount` | `float64` | Raw | Fractional price discount applied (`0.00` to `0.80`). |
| `Profit` | `float64` | Raw | Line-item net profit/loss in USD (`-$6,599.98` to `+$8,399.98`). |

---

## 2. Engineered Features & Quality Flags (Step 1 & Step 18)

| Column Name | Data Type | Formula / Logic | Business Purpose |
|---|---|---|---|
| `is_sales_outlier` | `int64` | `1` if `Sales > Q3 + 1.5*IQR` (`$498.93`) or `< Q1 - 1.5*IQR` | Flags high-dollar transactions (`1,167` lines, `11.68%`) without deleting genuine B2B revenue. |
| `is_profit_outlier` | `int64` | `1` if `Profit < -$39.72` or `> $70.82` | Flags extreme profit/loss lines (`1,881` lines, `18.82%`) preserved for root-cause loss analysis. |
| `order_month` | `string` | `Order Date` formatted as `YYYY-MM` | Monthly KPI aggregation, seasonality, and cohort analysis. |
| `order_year` | `int32` | Calendar year of `Order Date` (`2017–2020`) | Annual comparisons. |
| `order_quarter` | `string` | Quarter of `Order Date` (`2017Q1–2020Q4`) | Quarterly reporting. |
| `ship_days` | `int64` | `(Ship Date - Order Date)` in days | Fulfillment speed tracking. |
| `profit_margin` | `float64` | `Profit / Sales` | Line-level profitability ratio used in margin & root-cause analysis. |
| `discount_band` | `string` | Binned `Discount`: `0% (No Discount)`, `1-19% (Low)`, `20% (Standard)`, `21-49% (High)`, `50%+ (Heavy)` | Groups discount tiers to isolate where margin collapses. |
| `customer_tenure_days` | `int64` | `Order Date - min(Order Date per Customer ID)` | Measures repeat customer lifecycle age in days. |
| `is_loss_making` | `int64` | `1` if `Profit < 0` else `0` | Binary target for the predictive loss-making order classifier. |
| `sales_zscore` | `float64` | `(Sales - mean(Sales)) / std(Sales)` | Standardized `Sales` (zero mean, unit variance) so gradient-based models are not dominated by raw dollar scale. |

---

## 3. Normalized SQLite Schema (`data/processed/superstore.db`)

Built and populated by `etl.py`:
- **`customers`** (`customer_id` PK, `customer_name`, `segment`, `first_order_date`) — `793` rows.
- **`products`** (`product_id` PK, `category`, `sub_category`, `product_name`) — `1,862` rows (deduplicated deterministically on `product_id`).
- **`orders`** (`order_id` PK, `order_date`, `ship_date`, `ship_mode`, `customer_id` FK, `country_region`, `city`, `state`, `postal_code`, `region`, `order_month`, `order_year`, `order_quarter`, `ship_days`) — `5,009` rows.
- **`order_lines`** (`row_id` PK, `order_id` FK, `product_id` FK, `sales`, `quantity`, `discount`, `profit`, `profit_margin`, `discount_band`, `customer_tenure_days`, `is_loss_making`, `sales_zscore`, `is_sales_outlier`, `is_profit_outlier`) — `9,993` rows.
- **`superstore_clean`** — Denormalized analytical table joining `order_lines`, `orders`, `customers`, and `products` (`9,993` rows), indexed for fast filtering and aggregation.
