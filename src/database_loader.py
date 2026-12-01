import os
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

CLEAN_PATH = Path("data/processed/transactions_clean.csv")
QUALITY_LOG_PATH = Path("reports/data_quality_log.csv")


def load_env(env_path: Path = Path(".env")) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def main() -> None:
    load_env()
    db_url = (
        f"postgresql+psycopg2://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}"
        f"@{os.environ['DB_HOST']}:{os.environ['DB_PORT']}/{os.environ['DB_NAME']}"
    )
    engine = create_engine(db_url)

    print("Reading cleaned CSV...")
    df = pd.read_csv(CLEAN_PATH)

    with engine.begin() as conn:
        # Clear existing rows in dependency order so re-runs stay clean
        conn.execute(
            text(
                "TRUNCATE TABLE fact_transactions, dim_date, dim_transaction_type, "
                "dim_account, data_quality_log RESTART IDENTITY CASCADE;"
            )
        )

        # 1. dim_date
        dim_date = (
            df[["step", "transaction_hour", "transaction_day"]]
            .drop_duplicates()
            .rename(columns={"step": "date_key"})
            .sort_values("date_key")
        )
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)

        # 2. dim_transaction_type
        dim_type = pd.DataFrame({"transaction_type": sorted(df["type"].unique())})
        dim_type.to_sql("dim_transaction_type", conn, if_exists="append", index=False)
        type_map = pd.read_sql("SELECT type_key, transaction_type FROM dim_transaction_type", conn)
        type_lookup = dict(zip(type_map["transaction_type"], type_map["type_key"]))

        # 3. dim_account (unique accounts from both origin and destination)
        all_accounts = pd.Series(pd.concat([df["nameOrig"], df["nameDest"]]).unique(), name="account_id")
        dim_account = pd.DataFrame(
            {
                "account_id": all_accounts,
                "account_prefix": all_accounts.str[0],
            }
        )
        dim_account.to_sql("dim_account", conn, if_exists="append", index=False, chunksize=50_000)
        acc_map = pd.read_sql("SELECT account_key, account_id FROM dim_account", conn)
        acc_lookup = dict(zip(acc_map["account_id"], acc_map["account_key"]))

        # 4. fact_transactions
        fact_df = pd.DataFrame(
            {
                "transaction_id": df["transaction_id"],
                "date_key": df["step"],
                "type_key": df["type"].map(type_lookup),
                "source_account_key": df["nameOrig"].map(acc_lookup),
                "destination_account_key": df["nameDest"].map(acc_lookup),
                "amount": df["amount"],
                "log_amount": df["log_amount"],
                "is_fraud": df["isFraud"],
                "is_flagged_fraud": df["isFlaggedFraud"],
            }
        )
        fact_df.to_sql("fact_transactions", conn, if_exists="append", index=False, chunksize=50_000)

        # 5. data_quality_log
        dq_df = pd.read_csv(QUALITY_LOG_PATH)
        dq_df.to_sql("data_quality_log", conn, if_exists="append", index=False)

        print("\n=== POSTGRESQL ROW COUNTS ===")
        for table in ["dim_date", "dim_transaction_type", "dim_account", "fact_transactions", "data_quality_log"]:
            count = conn.execute(text(f"SELECT COUNT(*) FROM {table};")).scalar()
            print(f"{table}: {count:,}")


if __name__ == "__main__":
    main()
    