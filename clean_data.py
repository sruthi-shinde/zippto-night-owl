import pandas as pd
from pathlib import Path

folder = Path(__file__).parent

orders = pd.read_csv(folder / "orders.csv")
original_count = len(orders)

# Q10 asks for duplicate rows: count exact full-row copies only.
orders = orders.drop_duplicates().copy()
exact_duplicates_removed = original_count - len(orders)

# Track repeated delivered order IDs separately. They are a distinct
# business-key de-duplication step, not exact duplicate rows for Q10.
city_mapping = {
    "bombay": "Mumbai", "mumbai": "Mumbai",
    "blr": "Bengaluru", "bangalore": "Bengaluru", "bengaluru": "Bengaluru",
    "gurgaon": "Gurugram", "gurugram": "Gurugram",
    "hyd": "Hyderabad", "hyderabad": "Hyderabad",
}
orders["city"] = orders["city"].astype(str).str.strip().str.lower().map(city_mapping)

def convert_to_ist(row):
    timestamp = pd.Timestamp(row["created_at"])
    if row["source_system"] == "legacy_pos":
        # Legacy POS rows are stamped in UTC.
        if timestamp.tzinfo is None:
            timestamp = timestamp.tz_localize("UTC")
        return timestamp.tz_convert("Asia/Kolkata")
    # App timestamps are already IST local wall-clock times.
    if timestamp.tzinfo is not None:
        return timestamp.tz_convert("Asia/Kolkata")
    return timestamp.tz_localize("Asia/Kolkata")

orders["created_at_ist"] = orders.apply(convert_to_ist, axis=1)

delivered_mask = orders["status"].astype(str).str.upper().eq("DELIVERED")
delivered = orders[delivered_mask].copy()
other_rows = orders[~delivered_mask].copy()
repeated_delivered_id_rows_removed = int(delivered["order_id"].duplicated().sum())
delivered = delivered.drop_duplicates(subset=["order_id"], keep="first")

orders = pd.concat([delivered, other_rows], ignore_index=True)
orders = orders[~orders["is_test"].fillna(False).astype(bool)].copy()

orders.to_csv(folder / "cleaned_orders.csv", index=False)

# Count the original timestamp suffix before parsing. Parsing first converts
# UTC "Z" suffixes to "+00:00", which would undercount them.
raw_timestamp_strings = pd.read_csv(
    folder / "orders.csv",
    usecols=["created_at"],
    dtype={"created_at": "string"},
)["created_at"]
raw_utc_rows = int(raw_timestamp_strings.str.endswith("Z", na=False).sum())

print("========== FINAL CLEANING REPORT ==========")
print(f"Original raw rows: {original_count:,}")
print(f"Exact duplicate rows removed (Q10): {exact_duplicates_removed:,}")
print(f"Repeated delivered order-ID rows removed separately: {repeated_delivered_id_rows_removed:,}")
print(f"Raw rows with UTC Z timestamps (Q11): {raw_utc_rows:,}")
print(f"Final cleaned rows: {len(orders):,}")
print(f"Remaining test orders: {int(orders['is_test'].fillna(False).astype(bool).sum()):,}")
print(f"Remaining duplicate delivered IDs: {int(orders.loc[orders['status'].eq('DELIVERED'), 'order_id'].duplicated().sum()):,}")
print("Cities:", sorted(orders["city"].dropna().unique()))
print("Saved: cleaned_orders.csv")
