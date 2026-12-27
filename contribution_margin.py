import json
from pathlib import Path
import pandas as pd

folder = Path(__file__).resolve().parent
orders = pd.read_csv(folder / "cleaned_orders.csv")
stores = pd.read_csv(folder / "stores.csv")
rider_costs = pd.read_csv(folder / "cost_rider_by_hour.csv")
with open(folder / "cost_sheet.json", encoding="utf-8") as handle:
    cost_sheet = json.load(handle)

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")
delivered = orders[
    orders["status"].eq("DELIVERED")
    & (orders["created_at_ist"] >= launch_date)
].copy()
delivered["hour"] = delivered["created_at_ist"].dt.hour
delivered["hour_band"] = delivered["hour"].lt(4).map({True: "Night", False: "Day"})

# Follow the supplied cost-sheet definition. Refunds are reported separately
# for net GMV and refund rate; they are not deducted from this CM formula.
gross_margin = float(cost_sheet["gross_margin_on_goods"])
packaging_cost = float(cost_sheet["packaging_cost_per_order"])
night_store_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
delivered["net_revenue"] = (
    gross_margin * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)
delivered = delivered.merge(rider_costs, on="hour", how="left", validate="many_to_one")
if delivered["rider_cost_per_order"].isna().any():
    raise ValueError("Rider costs are missing for one or more order hours.")
delivered["rider_cost"] = delivered["rider_cost_per_order"]
delivered["packaging_cost"] = packaging_cost
delivered["variable_cm"] = delivered["net_revenue"] - delivered["rider_cost"] - delivered["packaging_cost"]

# The analysis window ends on the last delivered-order date. Charge all
# night-enabled stores for every calendar night in this inclusive window,
# even if an individual store has zero orders.
last_order_date = delivered["created_at_ist"].max().date()
night_dates = pd.date_range(start=launch_date.date(), end=last_order_date, freq="D")
number_of_nights = len(night_dates)
night_stores = stores[stores["night_enabled"].fillna(False).astype(bool)].copy()
store_night_cost_total = len(night_stores) * number_of_nights * night_store_cost

summary = delivered.groupby("hour_band").agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    variable_cm=("variable_cm", "sum"),
)
summary["night_store_cost"] = 0.0
summary.loc["Night", "night_store_cost"] = store_night_cost_total
summary["total_cm"] = summary["variable_cm"] - summary["night_store_cost"]
summary["cm_per_order"] = summary["total_cm"] / summary["orders"]
summary.to_csv(folder / "contribution_margin_night_day.csv")

night_orders = delivered[delivered["hour_band"].eq("Night")].copy()
city_summary = night_orders.groupby("city").agg(
    night_orders=("order_id", "count"),
    variable_cm=("variable_cm", "sum"),
)
stores_per_city = night_stores.groupby("city")["store_id"].nunique()
city_summary["night_store_cost"] = (
    city_summary.index.map(stores_per_city).fillna(0)
    * number_of_nights * night_store_cost
)
city_summary["total_cm"] = city_summary["variable_cm"] - city_summary["night_store_cost"]
city_summary["cm_per_night_order"] = city_summary["total_cm"] / city_summary["night_orders"]
city_summary = city_summary.sort_values("cm_per_night_order")
city_summary.to_csv(folder / "contribution_margin_by_city.csv")

print("Night-enabled stores:", len(night_stores))
print("Last delivered-order date:", last_order_date)
print("Nights in analysis period:", number_of_nights)
print(f"Total fixed night-store cost: ₹{store_night_cost_total:,.2f}")
print("\nNight/day contribution margin:")
print(summary.round(2))
print("\nCity night contribution margin:")
print(city_summary.round(2))
