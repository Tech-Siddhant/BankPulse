import pandas as pd

VALID_TYPES = {"CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"}
MIN_STEP = 1
MAX_STEP = 743


def run_validation_checks(df: pd.DataFrame) -> pd.DataFrame:
    """Run data-quality rules on the transaction DataFrame and return an audit log."""
    total_rows = len(df)

    checks = [
        ("non_negative_amount", int((df["amount"] < 0).sum())),
        ("valid_transaction_type", int((~df["type"].isin(VALID_TYPES)).sum())),
        ("binary_fraud_label", int((~df["isFraud"].isin([0, 1])).sum())),
        ("non_null_accounts", int((df["nameOrig"].isna() | df["nameDest"].isna()).sum())),
        ("valid_step_range", int((~df["step"].between(MIN_STEP, MAX_STEP)).sum())),
        ("no_exact_duplicates", int(df.duplicated().sum())),
    ]

    records = []
    for rule_name, failed_count in checks:
        records.append(
            {
                "rule_name": rule_name,
                "total_rows": total_rows,
                "failed_rows": failed_count,
                "passed_rows": total_rows - failed_count,
                "status": "PASS" if failed_count == 0 else "FAIL",
            }
        )

    return pd.DataFrame(records)