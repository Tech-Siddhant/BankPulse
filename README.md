<div align="center">

<img src="docs/bankpulse_banner.png" alt="BankPulse Banner" width="85%" />

**Banking transaction analytics, PostgreSQL star-schema warehousing, Power BI reporting, and leak-free fraud risk screening.**

Chunked 6.36M Ingestion • 6-Rule Data Quality Audit • PostgreSQL Star Schema • 16 SQL Queries • 4-Page Power BI Dashboard • Chronological ML (`0.3988` PR-AUC)

<p>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PostgreSQL-Star%20Schema-4169E1?style=flat&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Power%20BI-DAX%20Dashboard-F2C811?style=flat&logo=powerbi&logoColor=black" alt="Power BI" />
  <img src="https://img.shields.io/badge/Scikit--Learn-PR--AUC%200.3988-F7931E?style=flat&logo=scikitlearn&logoColor=white" alt="Scikit-Learn" />
  <img src="https://img.shields.io/badge/Data%20Quality-6%2F6%20Passed-2EA44F?style=flat" alt="Data Quality" />
  <img src="https://img.shields.io/badge/License-MIT-blue?style=flat" alt="MIT License" />
</p>

</div>

---

## Why I Built BankPulse

**BankPulse** is an end-to-end Data Analytics project built around a fictional digital bank (**NovaBank**) using the public synthetic [PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1) dataset (**6,362,620** mobile-money transactions over 743 hourly steps).

Instead of just loading a CSV and plotting charts, I built the full analytics workflow on an 8 GB RAM Linux laptop: streaming the 6.36M raw rows in chunks to build a reproducible **500,000-row** sample, validating data quality with an audit log, modeling a PostgreSQL star schema, writing 16 business SQL queries, building a 4-page Power BI dashboard, and training a leak-free fraud screening model.

---

## Architecture

```mermaid
flowchart LR
    A["PaySim Raw CSV (6.36M rows)"] --> B["Chunked Sampler (500k rows)"]
    B --> C["Validation & Cleaning (6 Rules)"]
    C --> D["PostgreSQL Star Schema (5 Tables)"]
    C --> E["Statistical EDA (4 Charts)"]
    C --> F["Chronological ML (PR-AUC 0.3988)"]
    D --> G["16 Analytical SQL Queries"]
    C --> H["Power BI + 11 DAX Measures"]
    F --> H
```

---

## Key Analytical Findings

- **100% of fraud happens in only 2 transaction types:** `TRANSFER` (`320` frauds, `0.763%` rate, `424.72M` value) and `CASH_OUT` (`313` frauds, `0.178%` rate, `546.68M` value). `PAYMENT`, `CASH_IN`, and `DEBIT` have `0` frauds.
- **Transfers drive value, not volume:** `TRANSFER` makes up only `8.39%` of transactions (`41,934 / 500,000`), yet has the highest average size (`900,308.82`) and `37.75B` total value.
- **Evening peak load:** Volume peaks between hours **18–20** (Hour `19` is busiest at `50,687` transactions), while Hour `16` carries the highest monetary value (`7.97B`).
- **Existing rule misses almost everything:** Across all 6.36M raw rows, PaySim's built-in rule (`isFlaggedFraud`, `TRANSFER > 200,000`) flagged only **`16`** out of **`8,213`** actual frauds.
- **Clean, verified data:** All `6` validation rules passed across `500,000` rows (`0` nulls, `0` negative amounts, `0` duplicates), and SQL `LEFT JOIN` checks confirmed `0` orphan foreign keys.

---

## Power BI Dashboard

Built in **Power BI Desktop** (`powerbi/BankPulse.pbix`) with **11 custom DAX measures** (`CALCULATE`, `DIVIDE`, `COUNTROWS`, `SUM`) across 4 pages:

1. **Executive Overview:** Top KPIs (`500K` txns, `89.52B` value, `179.05K` avg, `633` frauds, `971.41M` fraud value, `0.13%` rate), daily value trend, type breakdown, and hourly load.
2. **Transaction Analytics:** Volume vs. average ticket size, hourly/daily patterns, and Top 10 originating accounts.
3. **Risk Monitoring:** Fraud rate by type, Fraud vs. Normal ticket size, legacy rule comparison, and ML confusion matrix (`264` caught vs. `739` false alarms at `0.80` cutoff).
4. **Data Quality:** Audit scorecard (`6` rules checked, `500K` rows validated, `0` failures).

| Executive Overview | Transaction Analytics |
| :---: | :---: |
| <img src="powerbi/screenshots/page1_executive_overview.png" width="100%" alt="Executive Overview" /> | <img src="powerbi/screenshots/page2_transaction_analytics.png" width="100%" alt="Transaction Analytics" /> |
| **Risk Monitoring** | **Data Quality** |
| <img src="powerbi/screenshots/page3_risk_monitoring.png" width="100%" alt="Risk Monitoring" /> | <img src="powerbi/screenshots/page4_data_quality.png" width="100%" alt="Data Quality" /> |

---

## Machine Learning Progression & Trade-Offs

To keep the model honest, I excluded all four PaySim balance columns (`oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest`, `newbalanceDest`) because PaySim cancels fraudulent transactions in the simulator, creating artificial balance leakage. I also used a **chronological 70/30 split** (`350,786` train / `264` frauds; `149,214` test / `369` frauds) and evaluated on **PR-AUC** instead of accuracy (since predicting "not fraud" for everything gives `99.75%` accuracy while catching `0` frauds).

### How Performance Improved Step by Step (Test Set — Fraud Class `1`)

| Model | What Changed | Precision | Recall | F1-Score | PR-AUC | Caught (`of 369`) | False Alarms |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | Scaled linear baseline (`amount`, `log_amount`, time, one-hot `type`) | 1.86% | 69.65% | 0.0363 | `0.0330` | 257 | 13,526 |
| Decision Tree | Non-linear splits (`max_depth=10`) | 1.71% | 43.36% | 0.0329 | `0.1752` | 160 | 9,210 |
| Random Forest V1 | 100 trees (`max_depth=12`) | 9.99% | 32.52% | 0.1529 | `0.2210` | 120 | 1,081 |
| Random Forest V2 | Added past-only account counts (`cumcount`) | **10.32%** | 38.48% | **0.1628** | `0.2573` | 142 | **1,234** |
| HistGradientBoosting V3 | Added `amount_vs_type_median` & eligible-type flag | 6.29% | 66.12% | 0.1149 | `0.3480` | 244 | 3,636 |
| **HistGradientBoosting V4** | Trained only on `TRANSFER`/`CASH_OUT`, added past destination average (`shift(1)`) & hourly volume, smoothed boosting | 3.60% | **88.35%** | 0.0692 | **`0.3988`** | **326** | 8,723 |

**Result:** **HistGradientBoosting V4** improved PR-AUC **12×** over the baseline (`0.0330` → **`0.3988`**), roughly **160×** better than random guessing (`0.0025`).

### Decision Threshold Trade-Off (HistGradientBoosting V4)

At the default `0.50` cutoff, V4 triggers `8,723` false alarms—too many for a review team. Raising the cutoff balances fraud coverage against analyst workload:

| Cutoff | Frauds Caught (`of 369`) | Recall | False Alarms | Precision | Best Use |
| :---: | :---: | :---: | :---: | :---: | :--- |
| `0.50` | 326 | 88.3% | 8,723 | 3.6% | Broad screening, high review load |
| `0.70` | 284 | 77.0% | 3,777 | 7.0% | Mid-level alert filtering |
| **`0.80` (Recommended)** | **264** | **71.5%** | **739** | **26.3%** | **Strong balance: ~12× fewer false alarms** |
| `0.90` | 216 | 58.5% | 171 | 55.8% | High-confidence manual holds |

---

## SQL & PostgreSQL Star Schema

The data is normalized into 5 tables (`sql/schema.sql`) with primary/foreign keys and B-tree indexes:

- **`fact_transactions`** (`500,000` rows) — amounts, fraud flags, and foreign keys
- **`dim_account`** (`877,629` rows) — role-playing dimension joined twice for sender (`src`) and receiver (`dest`)
- **`dim_date`** (`598` rows) — simulation step, hour (`0–23`), and day (`1–31`)
- **`dim_transaction_type`** (`5` rows) — validated transaction categories
- **`data_quality_log`** (`6` rows) — Python validation pass/fail counts

All **16 SQL queries** are organized by business question in `sql/` (`transaction_analysis.sql`, `account_analysis.sql`, `risk_analysis.sql`, `data_quality.sql`) covering CTEs, `DENSE_RANK()`, `LAG()`, running totals, `CASE WHEN`, and `LEFT JOIN` orphan checks.

---

## Repository Structure

```text
BankPulse/
├── data/README.md                  # PaySim source, full 6.36M profile, limitations
├── docs/bankpulse_banner.png       # README banner logo
├── models/model_evaluation.md      # Detailed ML results & threshold trade-offs
├── notebooks/
│   ├── 03_exploratory_analysis.ipynb
│   └── 05_model_evaluation.ipynb
├── powerbi/
│   ├── BankPulse.pbix
│   └── screenshots/                # 4 dashboard page screenshots
├── reports/
│   ├── data_quality_log.csv
│   ├── business_insights.md
│   └── figures/                    # 4 Matplotlib/Seaborn EDA charts
├── sql/                            # schema.sql + 16 documented SQL queries
├── src/                            # inspect_and_sample.py, validation.py, data_cleaning.py, database_loader.py
├── .gitignore
├── requirements.txt
└── README.md
```

---

## How to Reproduce

```bash
git clone https://github.com/Tech-Siddhant/BankPulse.git
cd BankPulse
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Place PaySim Kaggle CSV at data/raw/paysim.csv, then run:
python src/inspect_and_sample.py
python src/data_cleaning.py

# Create PostgreSQL DB 'bankpulse', run sql/schema.sql, set .env credentials, then load:
python src/database_loader.py
```

Open `notebooks/03_exploratory_analysis.ipynb` and `notebooks/05_model_evaluation.ipynb` to reproduce the EDA charts and ML results, or open `powerbi/BankPulse.pbix` in Power BI Desktop.

---

## Limitations

- PaySim is a synthetic mobile-money simulation, not real bank customer history—this project demonstrates analytics and risk-screening methodology, not a production fraud engine.
- Customer demographics, payment channels (e.g., UPI/ATM), and payment success/failure statuses do not exist in PaySim and were not fabricated.
- Excluding simulator-leaked balance columns caps leak-free PR-AUC near `0.40`, reflecting the real overlap between normal and fraudulent transactions when only amount, type, and time are available.