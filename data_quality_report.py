
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

df = pd.read_csv(folder / "cleaned_orders.csv")

print("========== ZIPPT0 DATA QUALITY REPORT ==========")

print("\n1. Dataset overview")
print("Total cleaned rows:", len(df))
print("Unique order IDs:", df["order_id"].nunique())
print("Number of cities:", df["city"].nunique())

print("\n2. Order status distribution")
print(df["status"].value_counts())

print("\n3. Delivered orders")
delivered = df[df["status"] == "DELIVERED"]
print("Delivered orders:", len(delivered))
print("Missing delivery times:", delivered["delivered_minutes"].isna().sum())

print("\n4. Data integrity")
print("Duplicate order IDs in delivered data:",
      delivered["order_id"].duplicated().sum())

print("Test orders remaining:", df["is_test"].sum())

print("\n5. City standardization")
print(df["city"].value_counts())

print("\n6. Timestamp validation")
print("Missing IST timestamps:", df["created_at_ist"].isna().sum())

print("\n7. Refund information")
refunds = df[df["status"] == "REFUNDED"]
print("Refund rows:", len(refunds))
print("Refunded GMV:", round(refunds["gmv"].sum(), 2))

print("\n========== REPORT COMPLETE ==========")
