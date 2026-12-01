from pathlib import Path
import pandas as pd

RAW_PATH = Path("data/raw/paysim.csv")
SAMPLE_PATH = Path("data/raw/paysim_sample_500k.csv")

CHUNK_SIZE = 100_000
TARGET_ROWS = 500_000
SAMPLE_FRAC = 0.08

total_rows = 0
null_counts = None
type_counts = None
fraud_counts = None
flagged_counts = None
negative_amounts = 0
min_step, max_step = float("inf"), float("-inf")
sampled_chunks = []

for idx, chunk in enumerate(pd.read_csv(RAW_PATH, chunksize=CHUNK_SIZE)):
    total_rows += len(chunk)

    chunk_nulls = chunk.isnull().sum()
    null_counts = chunk_nulls if null_counts is None else null_counts.add(chunk_nulls, fill_value=0)

    chunk_types = chunk["type"].value_counts()
    type_counts = chunk_types if type_counts is None else type_counts.add(chunk_types, fill_value=0)

    chunk_fraud = chunk["isFraud"].value_counts()
    fraud_counts = chunk_fraud if fraud_counts is None else fraud_counts.add(chunk_fraud, fill_value=0)

    chunk_flagged = chunk["isFlaggedFraud"].value_counts()
    flagged_counts = chunk_flagged if flagged_counts is None else flagged_counts.add(chunk_flagged, fill_value=0)

    negative_amounts += int((chunk["amount"] < 0).sum())
    min_step = min(min_step, int(chunk["step"].min()))
    max_step = max(max_step, int(chunk["step"].max()))

    sampled_chunks.append(chunk.sample(frac=SAMPLE_FRAC, random_state=42 + idx))

print("=== FULL DATASET PROFILE ===")
print(f"Total rows: {total_rows:,}")
print(f"Step range: {min_step} to {max_step}")
print(f"Negative amounts: {negative_amounts}")
print("\nNull counts:\n", null_counts.astype(int))
print("\nTransaction types:\n", type_counts.astype(int).sort_values(ascending=False))
print("\nFraud distribution:\n", fraud_counts.astype(int))
print(f"Full fraud rate: {100 * fraud_counts.get(1, 0) / total_rows:.4f}%")
print("\nFlagged fraud distribution:\n", flagged_counts.astype(int))

sample_df = pd.concat(sampled_chunks, ignore_index=True)
if len(sample_df) > TARGET_ROWS:
    sample_df = sample_df.sample(n=TARGET_ROWS, random_state=42)
sample_df = sample_df.sort_values("step").reset_index(drop=True)
sample_df.to_csv(SAMPLE_PATH, index=False)

sample_fraud_rate = 100 * sample_df["isFraud"].mean()
print("\n=== 500K WORKING SAMPLE ===")
print(f"Sample shape: {sample_df.shape}")
print(f"Sample step range: {sample_df['step'].min()} to {sample_df['step'].max()}")
print(f"Sample fraud count: {int(sample_df['isFraud'].sum())} ({sample_fraud_rate:.4f}%)")
print(f"Exact duplicate rows in sample: {int(sample_df.duplicated().sum())}")
print(f"Saved to: {SAMPLE_PATH}")

