from pathlib import Path
import numpy as np
import pandas as pd

from validation import run_validation_checks

SAMPLE_PATH = Path("data/raw/paysim_sample_500k.csv")
CLEAN_PATH = Path("data/processed/transactions_clean.csv")
QUALITY_LOG_PATH = Path("reports/data_quality_log.csv")


def main() -> None:
    df = pd.read_csv(SAMPLE_PATH)

    # 1. Run validation rules and save audit log
    quality_log = run_validation_checks(df)
    QUALITY_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    quality_log.to_csv(QUALITY_LOG_PATH, index=False)

    print("=== DATA QUALITY AUDIT ===")
    print(quality_log.to_string(index=False))

    # 2. Assign a unique transaction_id
    df = df.reset_index(drop=True)
    df.insert(0, "transaction_id", [f"TXN_{i:06d}" for i in range(1, len(df) + 1)])

    # 3. Derive time and amount columns
    df["transaction_hour"] = df["step"] % 24
    df["transaction_day"] = ((df["step"] - 1) // 24) + 1
    df["log_amount"] = np.log1p(df["amount"])

    # 4. Verify primary key uniqueness and save cleaned dataset
    assert df["transaction_id"].is_unique, "transaction_id must be unique"
    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False)

    print(f"\nCleaned shape: {df.shape}")
    print(f"Saved cleaned data to: {CLEAN_PATH}")
    print(f"Saved quality log to: {QUALITY_LOG_PATH}")


if __name__ == "__main__":
    main()