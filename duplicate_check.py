
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent
orders = pd.read_csv(folder / "orders.csv")

print("===== DUPLICATE INVESTIGATION =====")

# Exact duplicate rows
print("\n1. Exact duplicate rows:")
print(orders.duplicated().sum())

# Repeated IDs grouped by status
print("\n2. Repeated order IDs by status:")
print(
    orders.groupby("order_id")["status"]
    .agg(["count", lambda x: ", ".join(sorted(set(x)))])
    .query("count > 1")
    .head(15)
)

# Repeated IDs among delivered rows
delivered = orders[orders["status"] == "DELIVERED"]

print("\n3. Repeated delivered order IDs:")
print(delivered["order_id"].duplicated().sum())

# IDs with multiple delivered records
print("\n4. Examples of repeated delivered IDs:")
print(
    delivered[delivered["order_id"].duplicated(keep=False)]
    .sort_values("order_id")
    .head(20)
    .to_string(index=False)
)

# Inspect rider cost file
print("\n5. RIDER COST FILE:")
rider_cost = pd.read_csv(folder / "cost_rider_by_hour.csv")
print("Rows:", len(rider_cost))
print("Columns:", rider_cost.columns.tolist())
print(rider_cost.head(30).to_string(index=False))

print("\n===== INVESTIGATION COMPLETE =====")
