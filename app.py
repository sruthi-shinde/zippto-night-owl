import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl | Business Dashboard",
    page_icon="🌙",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

st.title("🌙 Zippto Night Owl")
st.subheader("Are late-night orders making or losing money?")
st.caption(
    "Business performance | Analysis since 28 September 2026 | "
    "Night = 00:00–03:59 IST"
)


@st.cache_data
def load_data():
    required = [
        "orders.csv",
        "customers.csv",
        "stores.csv",
        "cost_rider_by_hour.csv",
        "experiment_assignment.csv",
        "cost_sheet.json",
    ]
    missing = [name for name in required if not (BASE_DIR / name).exists()]
    if missing:
        raise FileNotFoundError("Missing project files: " + ", ".join(missing))

    # Rebuild the cleaned file from the raw source so the dashboard and
    # documented SQL answers use the same duplicate and timestamp rules.
    clean_result = subprocess.run(
        [sys.executable, str(BASE_DIR / "clean_data.py")],
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    if clean_result.returncode != 0:
        raise RuntimeError(
            "clean_data.py failed: "
            + (clean_result.stderr[-2000:] or clean_result.stdout[-2000:])
        )

    orders = pd.read_csv(BASE_DIR / "cleaned_orders.csv")
    customers = pd.read_csv(BASE_DIR / "customers.csv")
    stores = pd.read_csv(BASE_DIR / "stores.csv")
    rider_costs = pd.read_csv(BASE_DIR / "cost_rider_by_hour.csv")
    assignments = pd.read_csv(BASE_DIR / "experiment_assignment.csv")
    with open(BASE_DIR / "cost_sheet.json", encoding="utf-8") as handle:
        costs = json.load(handle)

    # clean_data.py already writes created_at_ist with an explicit UTC offset.
    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"], errors="coerce")
    if orders["created_at_ist"].isna().any():
        raise ValueError("Some created_at_ist values could not be parsed.")

    orders["hour"] = orders["created_at_ist"].dt.hour
    orders["date"] = orders["created_at_ist"].dt.date
    orders["week"] = orders["created_at_ist"].dt.strftime("%G-W%V")
    orders["is_night"] = orders["hour"].between(0, 3)

    rider_costs["hour"] = pd.to_numeric(rider_costs["hour"], errors="raise")
    orders = orders.merge(rider_costs, on="hour", how="left", validate="many_to_one")
    if orders["rider_cost_per_order"].isna().any():
        raise ValueError("Rider costs are missing for one or more order hours.")

    # Keep the dimension join cardinality safe.
    stores_dim = stores[["store_id", "city", "night_enabled"]].drop_duplicates("store_id")
    orders = orders.merge(
        stores_dim.rename(columns={"city": "store_city"}),
        on="store_id",
        how="left",
        validate="many_to_one",
    )
    orders = orders.merge(
        assignments[["customer_id", "experiment_group"]].drop_duplicates("customer_id"),
        on="customer_id",
        how="left",
        validate="many_to_one",
    )

    # Refund rows are separate negative transactions linked with the -R suffix.
    refund_rows = orders[orders["status"].astype(str).str.upper().eq("REFUNDED")].copy()
    refund_rows["original_order_id"] = (
        refund_rows["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
    )
    refund_by_order = refund_rows.groupby("original_order_id")["gmv"].sum()
    orders["refund_gmv"] = orders["order_id"].map(refund_by_order).fillna(0.0)
    orders.loc[~orders["status"].astype(str).str.upper().eq("DELIVERED"), "refund_gmv"] = 0.0

    gross_margin = float(costs["gross_margin_on_goods"])
    packaging_cost = float(costs["packaging_cost_per_order"])
    orders["net_revenue"] = (
        gross_margin
        * (orders["gmv"].fillna(0) - orders["discount"].fillna(0))
        + orders["delivery_fee"].fillna(0)
    )
    orders["variable_cm"] = (
        orders["net_revenue"]
        - orders["rider_cost_per_order"]
        - packaging_cost
    )
    return orders, customers, stores, assignments, costs


try:
    orders, customers, stores, assignments, costs = load_data()
except Exception as exc:
    st.error(f"Could not load project data: {exc}")
    st.stop()

delivered_all = orders[
    orders["status"].astype(str).str.upper().eq("DELIVERED")
    & (orders["created_at_ist"] >= LAUNCH_DATE)
].copy()

if delivered_all.empty:
    st.warning("No delivered orders were found since launch.")
    st.stop()

# Full-period fixed store cost: every night-enabled store incurs cost every
# calendar night since launch, including store-nights with zero orders.
night_orders_all = delivered_all[delivered_all["is_night"]].copy()
night_enabled_stores = stores[stores["night_enabled"].fillna(False).astype(bool)].copy()
first_night = LAUNCH_DATE.date()
# The cost window ends on the last delivered-order date in the analysis data.
# Within that window, every night-enabled store is charged, even with zero orders.
last_order_date = delivered_all["created_at_ist"].max().date()
calendar_nights = len(pd.date_range(first_night, last_order_date, freq="D"))
store_cost_per_night = float(costs["night_store_cost_per_store_per_night_inr"])
fixed_night_cost_total = len(night_enabled_stores) * calendar_nights * store_cost_per_night
night_variable_cm = float(night_orders_all["variable_cm"].sum())
night_fully_loaded_cm = night_variable_cm - fixed_night_cost_total
night_fully_loaded_per_order = (
    night_fully_loaded_cm / len(night_orders_all) if len(night_orders_all) else 0.0
)

# Q8 repeat rate: among customers with at least one post-launch night order,
# the share who placed two or more night orders.
night_orders_per_customer = night_orders_all.groupby("customer_id")["order_id"].count()
night_repeat_rate = (
    float(night_orders_per_customer.ge(2).mean() * 100)
    if not night_orders_per_customer.empty else 0.0
)

# Global headline economics remain stable when a user changes dashboard filters.
st.header("Full-period Night Economics")
a, b, c, d, e = st.columns(5)
a.metric("Night orders", f"{len(night_orders_all):,}")
b.metric("Night-enabled stores", f"{len(night_enabled_stores):,}")
c.metric("Fixed night-store cost", f"₹{fixed_night_cost_total:,.0f}")
d.metric("Fully loaded CM / night order", f"₹{night_fully_loaded_per_order:,.2f}")
e.metric("Night repeat rate", f"{night_repeat_rate:.2f}%")
st.caption(
    f"Full-period fixed cost = {len(night_enabled_stores)} night-enabled stores × "
    f"{calendar_nights} calendar nights ({first_night} to {last_order_date}) × "
    f"₹{store_cost_per_night:,.0f}. This includes store-nights with zero orders. "
    "Filters below affect operational views, not this full-period KPI."
)


# Show fully loaded day/night margin side by side.
full_band_rows = []
for is_night, label in [(True, "Night"), (False, "Day")]:
    subset = delivered_all[delivered_all["is_night"].eq(is_night)]
    variable_total = float(subset["variable_cm"].sum())
    fixed_cost = fixed_night_cost_total if is_night else 0.0
    full_band_rows.append({
        "hour_band": label,
        "orders": len(subset),
        "variable_cm": variable_total,
        "fixed_night_store_cost": fixed_cost,
        "fully_loaded_cm": variable_total - fixed_cost,
        "fully_loaded_cm_per_order": (variable_total - fixed_cost) / len(subset),
    })
st.dataframe(pd.DataFrame(full_band_rows).round(2), use_container_width=True, hide_index=True)

st.subheader("Fully Loaded Night Margin by City")
city_night = night_orders_all.groupby("city").agg(
    night_orders=("order_id", "count"),
    variable_cm=("variable_cm", "sum"),
)
stores_by_city = night_enabled_stores.groupby("city")["store_id"].nunique()
city_night["night_store_cost"] = (
    city_night.index.map(stores_by_city).fillna(0)
    * calendar_nights
    * store_cost_per_night
)
city_night["fully_loaded_cm"] = city_night["variable_cm"] - city_night["night_store_cost"]
city_night["fully_loaded_cm_per_order"] = (
    city_night["fully_loaded_cm"] / city_night["night_orders"]
)
st.dataframe(
    city_night.reset_index().sort_values("fully_loaded_cm_per_order").round(2),
    use_container_width=True,
    hide_index=True,
)

st.divider()
st.sidebar.header("Operational Filters")
city_options = ["All"] + sorted(delivered_all["city"].dropna().unique().tolist())
selected_city = st.sidebar.selectbox("City", city_options)
band_options = ["All", "Night (00:00–03:59)", "Day (04:00–23:59)"]
selected_band = st.sidebar.selectbox("Hour band", band_options)
week_options = ["All"] + sorted(delivered_all["week"].dropna().unique().tolist())
selected_week = st.sidebar.selectbox("Week", week_options)
group_options = ["All", "control", "free_delivery"]
selected_group = st.sidebar.selectbox("Experiment group", group_options)

filtered = delivered_all.copy()
if selected_city != "All":
    filtered = filtered[filtered["city"] == selected_city]
if selected_band == "Night (00:00–03:59)":
    filtered = filtered[filtered["is_night"]]
elif selected_band == "Day (04:00–23:59)":
    filtered = filtered[~filtered["is_night"]]
if selected_week != "All":
    filtered = filtered[filtered["week"] == selected_week]
if selected_group != "All":
    filtered = filtered[filtered["experiment_group"] == selected_group]

st.header("Filtered Operational Performance")
n = len(filtered)
gmv = float(filtered["gmv"].sum()) if n else 0.0
aov = float(filtered["gmv"].mean()) if n else 0.0
on_time = (
    float((filtered["delivered_minutes"] <= filtered["promised_minutes"]).mean() * 100)
    if n else 0.0
)
variable_cm = float(filtered["variable_cm"].sum()) if n else 0.0
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Delivered orders", f"{n:,}")
k2.metric("Gross GMV", f"₹{gmv:,.0f}")
k3.metric("AOV", f"₹{aov:,.2f}")
k4.metric("On-time delivery", f"{on_time:.2f}%")
k5.metric("Variable CM / order", f"₹{variable_cm / n:,.2f}" if n else "₹0.00")
st.caption("Filtered variable CM excludes fixed night-store operating costs.")

st.subheader("Night vs Day")
if not filtered.empty:
    band_summary = filtered.assign(
        hour_band=np.where(filtered["is_night"], "Night", "Day")
    ).groupby("hour_band").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        aov=("gmv", "mean"),
        variable_cm=("variable_cm", "sum"),
        variable_cm_per_order=("variable_cm", "mean"),
        on_time_pct=("delivered_minutes", lambda x: (
            x <= filtered.loc[x.index, "promised_minutes"]
        ).mean() * 100),
    ).reset_index()
    st.dataframe(band_summary.round(2), use_container_width=True, hide_index=True)
    st.plotly_chart(
        px.bar(band_summary, x="hour_band", y="orders", color="hour_band",
               title="Delivered Orders: Night vs Day", text_auto=True),
        use_container_width=True,
    )

st.subheader("City Performance")
if not filtered.empty:
    city_summary = filtered.groupby("city").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        aov=("gmv", "mean"),
        variable_cm=("variable_cm", "sum"),
        variable_cm_per_order=("variable_cm", "mean"),
    ).reset_index()
    st.dataframe(city_summary.round(2), use_container_width=True, hide_index=True)
    st.plotly_chart(
        px.bar(city_summary, x="city", y="variable_cm", color="city",
               title="Filtered Variable Contribution Margin by City", text_auto=".2s"),
        use_container_width=True,
    )

    st.subheader("City → Store Drill-down")
    drill_city_options = sorted(filtered["city"].dropna().unique().tolist())
    if drill_city_options:
        drill_city = st.selectbox(
            "Select a city to inspect its stores",
            drill_city_options,
            key="store_drill_city",
        )
        store_view = filtered[filtered["city"] == drill_city]
        store_summary = store_view.groupby("store_id").agg(
            delivered_orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            aov=("gmv", "mean"),
            variable_cm=("variable_cm", "sum"),
            variable_cm_per_order=("variable_cm", "mean"),
        ).reset_index()
        st.dataframe(
            store_summary.sort_values("variable_cm_per_order").round(2),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(
            "Store results respect the selected city, hour band, week and experiment group filters."
        )

st.subheader("Weekly Performance")
if not filtered.empty:
    weekly = filtered.groupby("week").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        variable_cm=("variable_cm", "sum"),
    ).reset_index().sort_values("week")
    st.plotly_chart(
        px.line(weekly, x="week", y="orders", markers=True,
                title="Weekly Delivered Orders"),
        use_container_width=True,
    )
    st.plotly_chart(
        px.line(weekly, x="week", y="variable_cm", markers=True,
                title="Weekly Variable Contribution Margin"),
        use_container_width=True,
    )

st.header("Free-Delivery Experiment")
experiment_orders = delivered_all[
    delivered_all["is_night"]
    & delivered_all["experiment_group"].isin(["control", "free_delivery"])
].copy()
if not experiment_orders.empty:
    group_summary = experiment_orders.groupby("experiment_group").agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        variable_cm=("variable_cm", "sum"),
        converting_users=("customer_id", "nunique"),
    ).reset_index()
    assigned = assignments.groupby("experiment_group")["customer_id"].nunique()
    group_summary["assigned_users"] = group_summary["experiment_group"].map(assigned)
    group_summary["orders_per_assigned_user"] = (
        group_summary["night_orders"] / group_summary["assigned_users"]
    )
    group_summary["variable_cm_per_assigned_user"] = (
        group_summary["variable_cm"] / group_summary["assigned_users"]
    )
    group_summary["conversion_pct"] = (
        group_summary["converting_users"] / group_summary["assigned_users"] * 100
    )
    st.dataframe(group_summary.round(4), use_container_width=True, hide_index=True)
    st.caption(
        "Experiment economics are shown as variable CM per assigned user. "
        "Fixed store-night costs are shared operating costs and are not allocated "
        "to randomized user groups."
    )

st.caption(
    "Zippto Night Owl | Delivered orders since 28 September 2026 | "
    "All timestamps interpreted in Asia/Kolkata."
)
