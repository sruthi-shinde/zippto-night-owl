
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

# Load original and cleaned datasets
raw = pd.read_csv(folder / "orders.csv")
clean = pd.read_csv(folder / "cleaned_orders.csv")

# Recalculate duplicate counts from original data
exact_duplicates = raw.duplicated().sum()

after_exact = raw.drop_duplicates().copy()

delivered = after_exact[
    after_exact["status"] == "DELIVERED"
]

repeated_delivered_rows = delivered["order_id"].duplicated().sum()

# Total duplicate rows removed
total_duplicate_rows_removed = (
    exact_duplicates + repeated_delivered_rows
)

# Count UTC timestamps in the original dataset
utc_count = raw["created_at"].astype(str).str.endswith("Z").sum()

# Validation report
print("\n========== DATA CLEANING VALIDATION ==========")

print("Original rows:", len(raw))
print("Exact duplicate rows:", exact_duplicates)
print("Repeated delivered rows removed:", repeated_delivered_rows)
print("Total duplicate rows removed:", total_duplicate_rows_removed)
print("Original UTC timestamp rows:", utc_count)

print("\n========== CLEANED DATASET CHECKS ==========")

print("Cleaned rows:", len(clean))
print("Remaining test orders:", clean["is_test"].sum())

print(
    "Remaining duplicate delivered IDs:",
    clean[clean["status"] == "DELIVERED"]["order_id"].duplicated().sum()
)

print("\nStatus counts:")
print(clean["status"].value_counts())

print("\nCity counts:")
print(clean["city"].value_counts())

print("\nMissing values:")
print(clean.isnull().sum())

print("\nTimestamp range:")
print("Start:", clean["created_at_ist"].min())
print("End:", clean["created_at_ist"].max())

print("\n========== VALIDATION COMPLETE ==========")
