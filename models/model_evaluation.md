# Model Evaluation — BankPulse Risk Screening

## What We Built and Why
The goal of the machine learning stage is to screen banking transactions for unusual patterns that look like simulated fraud—not to claim a production-ready banking fraud engine.

To keep the evaluation honest, we followed two strict rules:
1. **No target leakage:** We excluded all four balance columns (`oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest`, `newbalanceDest`) because PaySim cancels fraudulent transactions in the simulator, which creates artificial balance patterns. We also excluded `isFlaggedFraud` since it is already a rule-based flag.
2. **Chronological 70/30 split:** We trained on earlier hours (`350,786` rows, `264` frauds) and tested on later hours (`149,214` rows, `369` frauds) so the model never learns from future transactions to predict the past.

## How We Improved Model Performance Step by Step

| Version & Model | What Changed | Precision (Fraud) | Recall (Fraud) | F1-Score | PR-AUC | Frauds Caught (of 369) | False Alarms |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | Baseline with amount, time, and one-hot `type` | 1.86% | 69.65% | 0.0363 | 0.0330 | 257 | 13,526 |
| Decision Tree | Non-linear splits (`max_depth=10`) | 1.71% | 43.36% | 0.0329 | 0.1752 | 160 | 9,210 |
| Random Forest V1 | 100 trees (`max_depth=12`) on V1 features | 9.99% | 32.52% | 0.1529 | 0.2210 | 120 | 1,081 |
| Random Forest V2 | Added past-only account counts (`cumcount`) | 10.32% | 38.48% | 0.1628 | 0.2573 | 142 | 1,234 |
| HistGradientBoosting V3 | Added `amount_vs_type_median` and eligible-type flag | 6.29% | 66.12% | 0.1149 | 0.3480 | 244 | 3,636 |
| **HistGradientBoosting V4** | Trained only on `TRANSFER`/`CASH_OUT`, added past destination average (`shift(1)`) and hourly volume, tuned boosting | 3.60% | **88.35%** | 0.0692 | **0.3988** | **326** | 8,723 |

### Why Each Step Helped
- **Why accuracy was ignored:** Only `0.25%` of test rows are fraud (`369 / 149,214`). Predicting "not fraud" for every transaction would give `99.75%` accuracy while catching zero fraud. A random model scores `0.0025` PR-AUC, so **V4 (`0.3988`) is ~160× better than random**.
- **Past-only destination history (`V2`):** Counting how many times a destination account had received money previously (`dest_prev_txn_count`) lifted PR-AUC from `0.2210` to `0.2573`, whereas sender history (`orig_prev_txn_count`) had `0.0000` importance because originating IDs rarely repeat in PaySim.
- **Type-relative amount (`V3`):** Dividing each transaction amount by the training median for its `type` helped separate unusually large transfers from normal payments, raising PR-AUC to `0.3480`.
- **Focusing on eligible types (`V4`):** Since `PAYMENT`, `CASH_IN`, and `DEBIT` have zero fraud cases in PaySim, training `HistGradientBoostingClassifier` only on `TRANSFER` and `CASH_OUT` (and assigning `0.0` probability to the other three types) lifted PR-AUC to **`0.3988`** and Recall to **`88.35%`**.

## Threshold Trade-Off (Operations vs. Fraud Coverage)
At the default `0.50` probability cutoff, V4 catches `326` frauds but triggers `8,723` false alarms—too many for a fraud operations team to review manually. Tuning the probability cutoff lets the business choose the right balance:

| Probability Cutoff | Frauds Caught (of 369) | Recall | False Alarms | Precision | Operational Takeaway |
| :---: | :---: | :---: | :---: | :---: | :--- |
| `0.50` (Default) | 326 | 88.3% | 8,723 | 3.6% | Maximum fraud coverage, high review workload |
| `0.70` | 284 | 77.0% | 3,777 | 7.0% | Cuts false alarms more than half |
| **`0.80` (Recommended)** | **264** | **71.5%** | **739** | **26.3%** | **Strong balance: catches 71.5% of fraud with ~12× fewer false alarms** |
| `0.90` | 216 | 58.5% | 171 | 55.8% | High-confidence queue for urgent manual blocking |

## Limitations
- Without customer demographics or non-simulated balance history, transactions of similar size and hour in `TRANSFER`/`CASH_OUT` still overlap, capping leak-free PR-AUC around `0.40`.
- Results reflect synthetic PaySim patterns and should not be generalized directly to live banking traffic.