
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent
orders = pd.read_csv(DATA_DIR / "orders.csv")

print("\n========== ZIPPTO DATA QUALITY AUDIT ==========")

# 1. Order status
print("\n1. ORDER STATUS")
print(orders["status"].value_counts(dropna=False))

# 2. Test orders
print("\n2. TEST ORDERS")
print(orders["is_test"].value_counts(dropna=False))

# 3. Duplicate investigation
print("\n3. DUPLICATES")
print("Exact duplicate rows:", orders.duplicated().sum())
print("Repeated order IDs:", orders["order_id"].duplicated().sum())
print("Unique order IDs:", orders["order_id"].nunique())

# 4. City spelling variations
print("\n4. CITY VALUES")
print(orders["city"].value_counts(dropna=False))

# 5. Timestamp formats
print("\n5. TIMESTAMP FORMATS")
timestamps = orders["created_at"].astype("string").str.strip()

utc_marker = timestamps.str.contains(
    r"(Z|[+-]00:00)$", case=False, regex=True, na=False
)

print("UTC-marked rows:", utc_marker.sum())
print("Rows without explicit UTC marker:", (~utc_marker).sum())

# 6. Timestamp source systems
print("\n6. SOURCE SYSTEM VS UTC MARKER")
print(pd.crosstab(orders["source_system"], utc_marker))

# 7. Refund investigation
print("\n7. REFUND ROWS")
refunds = orders[orders["status"] == "REFUNDED"]
print("Refund rows:", len(refunds))
print("Refund GMV total:", refunds["gmv"].sum())
print("Refund rows with negative GMV:", (refunds["gmv"] < 0).sum())
print("Unique refunded order IDs:", refunds["order_id"].nunique())

# 8. Missing values
print("\n8. MISSING VALUES")
print(orders.isnull().sum())

# 9. Numeric checks
print("\n9. NUMERIC SUMMARY")
print(orders[[
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes"
]].describe())

print("\n========== AUDIT COMPLETED ==========")
