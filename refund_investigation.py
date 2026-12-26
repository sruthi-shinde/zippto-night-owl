
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

df = pd.read_csv(folder / "cleaned_orders.csv")
df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])

delivered = df[df["status"] == "DELIVERED"].copy()
refunds = df[df["status"] == "REFUNDED"].copy()

delivered_ids = set(delivered["order_id"])
refund_ids = set(refunds["order_id"])

print("========== REFUND LINK INVESTIGATION ==========")

print("\n1. Record counts")
print("Delivered rows:", len(delivered))
print("Unique delivered IDs:", delivered["order_id"].nunique())
print("Refund rows:", len(refunds))
print("Unique refund IDs:", refunds["order_id"].nunique())

print("\n2. Order ID overlap")
print("Refund IDs found in delivered IDs:",
      len(refund_ids.intersection(delivered_ids)))
print("Refund IDs not found in delivered IDs:",
      len(refund_ids - delivered_ids))

print("\n3. Sample refund records")
print(refunds[
    ["order_id", "customer_id", "city", "created_at",
     "created_at_ist", "gmv", "status"]
].head(15).to_string(index=False))

print("\n4. Sample delivered records")
print(delivered[
    ["order_id", "customer_id", "city", "created_at_ist", "gmv"]
].head(15).to_string(index=False))

print("\n5. Refund date range")
print("First refund:", refunds["created_at_ist"].min())
print("Last refund:", refunds["created_at_ist"].max())

print("\n6. Example unmatched refund IDs")
unmatched = refunds[
    ~refunds["order_id"].isin(delivered_ids)
]

print(unmatched["order_id"].head(20).to_list())

print("\n========== INVESTIGATION COMPLETE ==========")
