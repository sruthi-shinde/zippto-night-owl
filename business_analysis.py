
import pandas as pd
import json
from pathlib import Path

folder = Path(__file__).parent

# Load cleaned data
orders = pd.read_csv(folder / "cleaned_orders.csv")

# Load cost information
with open(folder / "cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

rider_cost = pd.read_csv(folder / "cost_rider_by_hour.csv")

# Convert timestamp to datetime
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

# Keep delivered, non-test orders
delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["is_test"] == False)
].copy()

# Extract date and hour
delivered["date"] = delivered["created_at_ist"].dt.date
delivered["hour"] = delivered["created_at_ist"].dt.hour

# Night = 00:00 to before 04:00
delivered["hour_band"] = delivered["hour"].apply(
    lambda x: "Night" if 0 <= x < 4 else "Day"
)

# Since launch: September 28, 2026
launch_date = pd.Timestamp("2026-09-28").date()

since_launch = delivered[
    delivered["date"] >= launch_date
].copy()

print("\n========== ZIPPT0 BUSINESS ANALYSIS ==========")

# 1. Total cleaned delivered orders
print("\n1. Total cleaned delivered orders:")
print(len(delivered))

# 2. Delivered orders since launch
print("\n2. Delivered orders since launch:")
print(len(since_launch))

# 3. Night vs Day orders since launch
print("\n3. Night vs Day orders:")
print(since_launch["hour_band"].value_counts())

# 4. Night order share
night_orders = (since_launch["hour_band"] == "Night").sum()
total_orders = len(since_launch)

night_share = night_orders / total_orders * 100

print("\n4. Night order share:")
print(round(night_share, 2), "%")

# 5. AOV by hour band
print("\n5. Average order value (GMV):")
print(
    since_launch.groupby("hour_band")["gmv"]
    .mean()
    .round(2)
)

# 6. On-time delivery percentage
since_launch["on_time"] = (
    since_launch["delivered_minutes"] <=
    since_launch["promised_minutes"]
)

print("\n6. On-time delivery percentage:")
print(
    since_launch.groupby("hour_band")["on_time"]
    .mean()
    .mul(100)
    .round(2)
)

print("\n========== BASIC ANALYSIS COMPLETE ==========")
