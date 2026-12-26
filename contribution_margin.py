
import pandas as pd
import json
from pathlib import Path

folder = Path(__file__).parent

# Load data
orders = pd.read_csv(folder / "cleaned_orders.csv")
stores = pd.read_csv(folder / "stores.csv")
rider_costs = pd.read_csv(folder / "cost_rider_by_hour.csv")

with open(folder / "cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])

# Business assumptions from cost_sheet.json
gross_margin = cost_sheet["gross_margin_on_goods"]
packaging_cost = cost_sheet["packaging_cost_per_order"]
night_store_cost = cost_sheet[
    "night_store_cost_per_store_per_night_inr"
]

# 1. Delivered orders since launch
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch_date)
].copy()

delivered["date"] = delivered["created_at_ist"].dt.date
delivered["hour"] = delivered["created_at_ist"].dt.hour

delivered["hour_band"] = delivered["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

# 2. Link refunds using the -R suffix
refunds = orders[orders["status"] == "REFUNDED"].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

refund_totals = (
    refunds.groupby("original_order_id", as_index=False)["gmv"]
    .sum()
    .rename(columns={"gmv": "refund_gmv"})
)

delivered = delivered.merge(
    refund_totals,
    left_on="order_id",
    right_on="original_order_id",
    how="left"
)

delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0)

# 3. Calculate net revenue after refunds and discounts
delivered["net_revenue"] = (
    gross_margin *
    (delivered["gmv"] + delivered["refund_gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)

# 4. Add rider cost by order hour
delivered = delivered.merge(
    rider_costs,
    on="hour",
    how="left"
)

delivered["rider_cost"] = delivered["rider_cost_per_order"]
delivered["packaging_cost"] = packaging_cost

# 5. Calculate night store operating cost
night_stores = stores[stores["night_enabled"] == True].copy()

# Use the last date in the FULL cleaned dataset,
# not just the last date containing a delivered order.
last_date = orders["created_at_ist"].max().date()

night_dates = pd.date_range(
    start=launch_date.date(),
    end=last_date,
    freq="D"
).date

number_of_nights = len(night_dates)

# Every night-enabled store incurs cost every night,
# even if it receives zero orders.
store_night_cost_total = (
    len(night_stores) * number_of_nights * night_store_cost
)

print("========== NIGHT STORE COST CHECK ==========")
print("Night-enabled stores:", len(night_stores))
print("Analysis start date:", launch_date.date())
print("Analysis end date:", last_date)
print("Nights in analysis period:", number_of_nights)
print("Total night store cost: ₹", round(store_night_cost_total, 2))

# 6. Calculate contribution before night store cost
delivered["cm_before_store_cost"] = (
    delivered["net_revenue"]
    - delivered["rider_cost"]
    - delivered["packaging_cost"]
)

# 7. Night/day contribution margin
summary = delivered.groupby("hour_band").agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    cm_before_store_cost=("cm_before_store_cost", "sum")
)

# All night store costs are charged to the night segment
summary["night_store_cost"] = 0.0
summary.loc["Night", "night_store_cost"] = store_night_cost_total

summary["total_cm"] = (
    summary["cm_before_store_cost"]
    - summary["night_store_cost"]
)

summary["cm_per_order"] = (
    summary["total_cm"] / summary["orders"]
)

print("\n========== NIGHT VS DAY CONTRIBUTION MARGIN ==========")
print(summary.round(2))

# 8. City-level night contribution margin
night_orders = delivered[
    delivered["hour_band"] == "Night"
].copy()

city_summary = night_orders.groupby("city").agg(
    night_orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    cm_before_store_cost=("cm_before_store_cost", "sum")
)

# Fixed store costs by city, including zero-order store-nights
night_stores["city"] = night_stores["city"].str.strip()

stores_per_city = (
    night_stores.groupby("city")["store_id"].nunique()
)

city_summary["night_store_cost"] = (
    stores_per_city * number_of_nights * night_store_cost
)

city_summary["total_cm"] = (
    city_summary["cm_before_store_cost"]
    - city_summary["night_store_cost"]
)

city_summary["cm_per_night_order"] = (
    city_summary["total_cm"] / city_summary["night_orders"]
)

city_summary = city_summary.sort_values(
    "cm_per_night_order"
)

print("\n========== NIGHT CONTRIBUTION MARGIN BY CITY ==========")
print(city_summary.round(2))

# 9. Save output files
summary.to_csv(folder / "contribution_margin_night_day.csv")
city_summary.to_csv(folder / "contribution_margin_by_city.csv")

print("\nSaved:")
print("contribution_margin_night_day.csv")
print("contribution_margin_by_city.csv")

print("\nCONTRIBUTION MARGIN ANALYSIS COMPLETE")
