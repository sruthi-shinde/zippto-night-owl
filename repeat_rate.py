
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

# 1. Load cleaned data
orders = pd.read_csv(folder / "cleaned_orders.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

# 2. Define launch date
launch_date = pd.Timestamp(
    "2026-09-28",
    tz="Asia/Kolkata"
)

# 3. Filter delivered orders since launch
delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch_date)
].copy()

# 4. Identify night orders (00:00 to before 04:00)
delivered["hour"] = delivered["created_at_ist"].dt.hour

night_orders = delivered[
    (delivered["hour"] >= 0) &
    (delivered["hour"] < 4)
].copy()

# 5. Count night orders per customer
customer_night_orders = (
    night_orders.groupby("customer_id")["order_id"]
    .nunique()
)

# 6. Calculate repeat rate
customers_with_night_orders = len(customer_night_orders)

repeat_customers = (
    customer_night_orders >= 2
).sum()

repeat_rate = (
    repeat_customers / customers_with_night_orders * 100
    if customers_with_night_orders > 0
    else 0
)

# 7. Print results
print("========== NIGHT REPEAT RATE ANALYSIS ==========")

print("Delivered orders since launch:", len(delivered))
print("Total night orders:", len(night_orders))

print(
    "Customers with at least 1 night order:",
    customers_with_night_orders
)

print(
    "Customers with 2 or more night orders:",
    repeat_customers
)

print(
    "Customers with only 1 night order:",
    customers_with_night_orders - repeat_customers
)

print("Night repeat rate:", round(repeat_rate, 2), "%")

# 8. Save customer-level results
customer_summary = customer_night_orders.reset_index()

customer_summary.columns = [
    "customer_id",
    "night_order_count"
]

customer_summary["is_repeat_customer"] = (
    customer_summary["night_order_count"] >= 2
)

customer_summary.to_csv(
    folder / "night_repeat_rate_by_customer.csv",
    index=False
)

# 9. Save summary
summary = pd.DataFrame([{
    "customers_with_night_orders": customers_with_night_orders,
    "repeat_customers": repeat_customers,
    "single_order_customers": (
        customers_with_night_orders - repeat_customers
    ),
    "night_repeat_rate_percent": round(repeat_rate, 2)
}])

summary.to_csv(
    folder / "night_repeat_rate_summary.csv",
    index=False
)

print("\nSaved:")
print("night_repeat_rate_by_customer.csv")
print("night_repeat_rate_summary.csv")

print("\nNIGHT REPEAT RATE ANALYSIS COMPLETE")
