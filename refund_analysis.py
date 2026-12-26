
import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

df = pd.read_csv(folder / "cleaned_orders.csv")
df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])

# Separate delivered orders and refund records
delivered = df[df["status"] == "DELIVERED"].copy()
refunds = df[df["status"] == "REFUNDED"].copy()

# Remove -R suffix from refund IDs
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

# Aggregate refunds by original order ID
refund_totals = (
    refunds.groupby("original_order_id", as_index=False)["gmv"]
    .sum()
    .rename(columns={"gmv": "refund_gmv"})
)

# Link refund records to original delivered orders
analysis = delivered.merge(
    refund_totals,
    left_on="order_id",
    right_on="original_order_id",
    how="left"
)

analysis["refund_gmv"] = analysis["refund_gmv"].fillna(0)

# Keep orders since launch
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

analysis = analysis[
    analysis["created_at_ist"] >= launch_date
].copy()

# Night/day classification
analysis["hour"] = analysis["created_at_ist"].dt.hour

analysis["hour_band"] = analysis["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

print("========== REFUND MATCHING ==========")
print("Delivered orders since launch:", len(analysis))
print("Orders with refunds:", (analysis["refund_gmv"] < 0).sum())
print("Total refund amount:", round(analysis["refund_gmv"].sum(), 2))

# Net GMV by city
city_summary = analysis.groupby("city").agg(
    delivered_orders=("order_id", "count"),
    gross_gmv=("gmv", "sum"),
    refund_gmv=("refund_gmv", "sum")
)

city_summary["net_gmv"] = (
    city_summary["gross_gmv"] + city_summary["refund_gmv"]
)

city_summary = city_summary.sort_values(
    "net_gmv", ascending=False
)

print("\n========== NET GMV BY CITY ==========")
print(city_summary.round(2))

# Refund rate by night/day
band_summary = analysis.groupby("hour_band").agg(
    orders=("order_id", "count"),
    gross_gmv=("gmv", "sum"),
    refund_gmv=("refund_gmv", "sum")
)

band_summary["refund_rate_pct"] = (
    -band_summary["refund_gmv"] /
    band_summary["gross_gmv"] * 100
)

print("\n========== REFUND RATE: NIGHT VS DAY ==========")
print(band_summary.round(2))

# Save outputs
city_summary.to_csv(folder / "net_gmv_by_city.csv")
band_summary.to_csv(folder / "refund_rate_by_hour_band.csv")

print("\nSaved updated analysis files.")
print("REFUND ANALYSIS COMPLETE")
