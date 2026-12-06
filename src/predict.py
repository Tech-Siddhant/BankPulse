from pathlib import Path
import joblib
import numpy as np
import pandas as pd

from validation import run_validation_checks

HISTORY_PATH = Path("data/processed/transactions_clean.csv")
MODEL_PATH = Path("models/hgb_model_v4.joblib")
NEW_INPUT_PATH = Path("data/raw/new_transactions_test.csv")
OUTPUT_PRED_PATH = Path("data/processed/new_predictions_test.csv")
THRESHOLD = 0.80


def main() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found at {MODEL_PATH}. Save model_hgb_v4 first.")

    # 1. Load new incoming transactions
    new_df = pd.read_csv(NEW_INPUT_PATH)
    print(f"Loaded {len(new_df)} new transactions from {NEW_INPUT_PATH}")

    # 2. Validate incoming rows using our existing validation.py rules
    audit = run_validation_checks(new_df)
    print("\n=== INCOMING DATA QUALITY CHECK ===")
    print(audit[["rule_name", "failed_rows", "status"]].to_string(index=False))

    # 3. Clean & engineer time/amount columns (same logic as data_cleaning.py)
    new_df = new_df.copy()
    new_df["transaction_id"] = [f"NEW_{i:04d}" for i in range(1, len(new_df) + 1)]
    new_df["transaction_hour"] = new_df["step"] % 24
    new_df["transaction_day"] = ((new_df["step"] - 1) // 24) + 1
    new_df["log_amount"] = np.log1p(new_df["amount"])

    # 4. Load historical transactions to compute past-only medians & receiver stats
    hist_df = pd.read_csv(
        HISTORY_PATH, usecols=["step", "type", "amount", "nameDest"]
    )
    type_medians = hist_df.groupby("type")["amount"].median()
    dest_stats = hist_df.groupby("nameDest")["amount"].agg(["count", "mean"])

    new_df["amount_vs_type_median"] = new_df["amount"] / new_df["type"].map(type_medians)
    new_df["dest_prev_txn_count"] = new_df["nameDest"].map(dest_stats["count"]).fillna(0)
    new_df["dest_prev_mean_amount"] = new_df["nameDest"].map(dest_stats["mean"]).fillna(0)

    # Hourly transaction count within the incoming batch
    new_df["step_txn_count"] = new_df.groupby("step")["transaction_id"].transform("count")

    # 5. Build exact feature matrix expected by best_model_v4.joblib
    model = joblib.load(MODEL_PATH)
    feature_cols_v4 = [
        "amount",
        "log_amount",
        "transaction_hour",
        "transaction_day",
        "dest_prev_txn_count",
        "dest_prev_mean_amount",
        "amount_vs_type_median",
        "step_txn_count",
    ]
    X_new = pd.concat(
        [new_df[feature_cols_v4], pd.get_dummies(new_df["type"], prefix="type", dtype=int)],
        axis=1,
    )
    # Ensure all 5 type_* columns exist in the exact order used during training
    X_new = X_new.reindex(columns=model.feature_names_in_, fill_value=0)

    # 6. Score only eligible types (TRANSFER, CASH_OUT); others get 0.0
    probs = np.zeros(len(new_df))
    eligible = new_df["type"].isin(["TRANSFER", "CASH_OUT"]).values
    if eligible.any():
        probs[eligible] = model.predict_proba(X_new.loc[eligible])[:, 1]

    new_df["fraud_probability"] = probs.round(4)
    new_df["predicted_fraud"] = (probs >= THRESHOLD).astype(int)

    # 7. Save & display predictions
    cols_to_show = [
        "transaction_id",
        "step",
        "type",
        "amount",
        "fraud_probability",
        "predicted_fraud",
    ]
    new_df[cols_to_show].to_csv(OUTPUT_PRED_PATH, index=False)

    print("\n=== PREDICTIONS ON NEW TRANSACTIONS (THRESHOLD = 0.80) ===")
    print(new_df[cols_to_show].to_string(index=False))
    print(f"\nSaved test predictions to: {OUTPUT_PRED_PATH}")


if __name__ == "__main__":
    main()