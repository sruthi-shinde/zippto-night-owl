import pandas as pd
from pathlib import Path

folder = Path(__file__).resolve().parent
raw = pd.read_csv(folder / "orders.csv", dtype={"created_at": "string"})
original_rows = len(raw)

# Q10 exact full-row duplicate copies are counted separately from repeated keys.
exact_duplicate_rows = int(raw.duplicated().sum())
raw_utc_rows = int(raw["created_at"].str.endswith("Z", na=False).sum())
orders = raw.drop_duplicates().copy()

# Refund IDs ending in -R are transactions linked to their parent order.
orders["order_id"] = orders["order_id"].astype(str).str.replace(r"-R$", "", regex=True)

city_mapping = {
    "bombay": "Mumbai", "mumbai": "Mumbai",
    "blr": "Bengaluru", "bangalore": "Bengaluru", "bengaluru": "Bengaluru",
    "gurgaon": "Gurugram", "gurugram": "Gurugram",
    "hyd": "Hyderabad", "hyderabad": "Hyderabad",
}
orders["city"] = orders["city"].astype(str).str.strip().str.lower().map(city_mapping)

# Legacy POS timestamps are UTC (Z); app timestamps are already IST.
legacy_utc = orders["created_at"].str.endswith("Z", na=False)
timestamps_utc = pd.Series(pd.NaT, index=orders.index, dtype="datetime64[ns, UTC]")
timestamps_utc.loc[legacy_utc] = pd.to_datetime(
    orders.loc[legacy_utc, "created_at"], utc=True, format="mixed"
)
app_local = pd.to_datetime(orders.loc[~legacy_utc, "created_at"], format="mixed")
timestamps_utc.loc[~legacy_utc] = (
    app_local.dt.tz_localize("Asia/Kolkata").dt.tz_convert("UTC")
)
orders["created_at_ist"] = timestamps_utc.dt.tz_convert("Asia/Kolkata")

# One row per canonical parent order ID + status; retain the earliest timestamp.
after_exact_count = len(orders)
orders = orders.sort_values("created_at_ist").drop_duplicates(
    subset=["order_id", "status"], keep="first"
).copy()
business_key_duplicate_rows = after_exact_count - len(orders)

orders["is_test"] = orders["is_test"].astype(str).str.strip().str.lower().eq("true")
test_rows_removed = int(orders["is_test"].sum())
orders = orders.loc[~orders["is_test"]].copy()
orders.to_csv(folder / "cleaned_orders.csv", index=False)

print("========== FINAL CLEANING REPORT ==========")
print(f"Original raw rows: {original_rows:,}")
print(f"Exact duplicate full rows removed: {exact_duplicate_rows:,}")
print(f"Additional non-identical repeated order_id + status rows removed: {business_key_duplicate_rows:,}")
print(f"UTC-stamped raw rows: {raw_utc_rows:,}")
print(f"Test rows removed after de-duplication: {test_rows_removed:,}")
print(f"Final cleaned rows: {len(orders):,}")
print("Status counts after cleaning:", orders["status"].value_counts().to_dict())
print(f"Remaining repeated order_id + status rows: {int(orders.duplicated(['order_id', 'status']).sum()):,}")
print("Cities:", sorted(orders["city"].dropna().unique()))
print("Saved: cleaned_orders.csv")
