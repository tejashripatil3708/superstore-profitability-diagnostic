# Executive Memo: Superstore Profitability Diagnostic

**To:** Regional Sales Manager  
**From:** Data Analytics  
**Subject:** Root Causes of Margin Erosion & Prioritized Recovery Plan (`2017–2020`)  

---

## 1. Executive Summary
Across **5,009 orders** (`9,993` cleaned order lines, `$2,296,919.49` revenue), Superstore generated **$286,409.08** in net profit (**12.47% margin**). However, **1,870 order lines (18.71%)** and **1,022 orders (20.40%)** lost money, destroying **-$156,119.23** in gross profit. The primary root cause is **unconstrained discounting above 20%**, concentrated in **Furniture (`Tables`, `Bookcases`)** and the **Central** region (`24.04%` average discount vs. `10.93%` in West).

---

## 2. Key Diagnostic Findings (Verified Data)
1. **The 20% Discount Tipping Point:** Discount rate correlates strongly negatively with line profit margin (`Pearson r = -0.8645`, `p < 0.001`).
   - **0% Discount (`4,798` lines):** `+$320,987.60` profit, **29.51% margin**, **0.00% loss rate**.
   - **20% Discount (`3,657` lines):** `+$90,337.31` profit, **11.82% margin**, **13.73% loss rate**.
   - **21–49% Discount (`470` lines):** **-$38,298.52** profit, **-16.00% margin**, **90.43% loss rate**.
   - **50%+ Discount (`922` lines):** **-$97,065.48** profit, **-78.82% margin**, **100.00% loss rate**.
   - *Statistical confirmation:* Discounted lines average **-$6.66** profit vs. **+$66.90** on non-discounted lines (Welch *t* = `15.74`, `p = 4.45e-55`).
2. **Regional & Sub-Category Bleeding:** **Central** trails at **7.92% margin** (`$39,706.36` profit) vs. **West** at **14.94%** (`$108,418.45`), a statistically significant profit-per-line gap (`$17.09` vs. `$33.85`, Welch *t* = `-2.47`, `p = 0.0136`). Three sub-categories are net loss-makers: **Tables (`-$17,725.48`)**, **Bookcases (`-$3,472.56`)**, and **Supplies (`-$1,189.10`)**, while **Texas (`-$25,729.36`)**, **Ohio (`-$16,959.32`)**, **Pennsylvania (`-$15,559.96`)**, and **Illinois (`-$12,607.89`)** account for the steepest state losses.
3. **High Value Concentration (Pareto & RFM):** Just **20% of customers (`159` of `793`)** drive **81.66%** of net profit, while **145 "At Risk" high-frequency customers** (`$78,371.56` historical profit) have not ordered in `221` days on average.

---

## 3. Three Prioritized Recommendations
1. **Priority 1 — Cap Standard Line Discounts at 20% (Require VP Approval Above 20%):**
   - *Action:* Enforce a hard POS/CRM discount guardrail at **20%** across all regions, starting immediately in **Texas, Illinois, Ohio, and Pennsylvania**.
   - *Expected Impact (**ESTIMATE**):* Applying `New_Sales = (Sales / (1 - Discount)) × (1 - min(Discount, 0.20))` raises simulated total profit from `$286,409.08` to **$505,559.88 (`+$219,150.80` / `+76.52%`)** under a 0%-churn baseline, or **$484,613.18 (`+$198,204.10` / `+69.20%`)** assuming a conservative **25% cancellation rate** on previously >20%-discounted lines.
2. **Priority 2 — Reprice or Bundle Loss-Making Sub-Categories (`Tables`, `Bookcases`, `Supplies`) & Deploy Pre-Quote Loss Classifier:**
   - *Action:* Eliminate >20% promotional discounting on `Tables` (`63.64%` loss rate) and `Bookcases` (`47.81%` loss rate), and embed our validated **Logistic Regression loss-prediction gate (`91.87%` precision, `0.8473` F1, `0.9846` ROC-AUC)** into quote approval so risky line items are flagged before checkout.
3. **Priority 3 — Re-Engage the 145 "At Risk" High-Margin Customers Without Deep Price Cuts:**
   - *Action:* Launch targeted win-back outreach to the **145 At Risk RFM accounts** (`$78,371.56` historical profit, `15.86%` margin) using **10–15% loyalty bundles** or free expedited shipping rather than 30–50% margin-destroying markdowns.

---

## 4. Key Risks & Mitigations
- **Volume Churn on Price-Sensitive Accounts:** Customers accustomed to 30–50% discounts may walk away. *Mitigation:* Pilot the 20% cap in Central (`Texas`/`Illinois`) first for 60 days and monitor order conversion against our 25%-churn sensitivity threshold.
- **Inventory Overstocking in `Tables` / `Binders`:** Lowering heavy markdowns can slow clearance of slow-moving SKUs. *Mitigation:* Shift clearance from blanket line discounts to minimum-order bundles paired with high-margin `Copiers` (`37.20%` margin) and `Paper` (`43.39%` margin).
- **Q1 Seasonal Cash-Flow Dip:** Historical Q4 peaks (`Nov $352.5k`, `Dec $325.3k`) drop sharply in Q1 (`Jan $94.9k`, `Feb $59.8k`); avoid panicked Q1 discounting to chase top-line volume.
