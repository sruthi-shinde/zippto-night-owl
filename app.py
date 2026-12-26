
import json
from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Owl | Business Dashboard",
    page_icon="🌙",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

st.title("🌙 Zippto Night Owl")
st.subheader("Are late-night orders making or losing money?")
st.caption("Business performance | 16-week dataset | Night operations launched September 28, 2026")

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_data():
    orders = pd.read_csv(BASE_DIR / "cleaned_orders.csv")
    customers = pd.read_csv(BASE_DIR / "customers.csv")
    stores = pd.read_csv(BASE_DIR / "stores.csv")
    rider_costs = pd.read_csv(BASE_DIR / "cost_rider_by_hour.csv")
    assignments = pd.read_csv(BASE_DIR / "experiment_assignment.csv")

    with open(BASE_DIR / "cost_sheet.json", "r") as f:
        costs = json.load(f)

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"], utc=True
    ).dt.tz_convert("Asia/Kolkata")

    orders["hour"] = orders["created_at_ist"].dt.hour
    orders["date"] = orders["created_at_ist"].dt.date
    orders["week"] = orders["created_at_ist"].dt.strftime("%G-W%V")

    orders["is_night"] = orders["hour"].between(0, 3)

    orders = orders.merge(
        rider_costs,
        on="hour",
        how="left"
    )

    orders = orders.merge(
        stores[["store_id", "night_enabled"]],
        on="store_id",
        how="left"
    )

    orders = orders.merge(
        assignments[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left"
    )

    # Refund records are separate rows with order IDs ending -R.
    refund_rows = orders[
        orders["status"].astype(str).str.upper().eq("REFUNDED")
    ].copy()

    refund_rows["original_order_id"] = (
        refund_rows["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
    )

    refund_lookup = (
        refund_rows.groupby("original_order_id")["gmv"]
        .sum()
        .rename("refund_gmv")
    )

    orders["refund_gmv"] = (
        orders["order_id"].map(refund_lookup).fillna(0)
    )

    orders["refund_gmv"] = np.where(
        orders["status"].eq("DELIVERED"),
        orders["refund_gmv"],
        0
    )

    # Contribution margin calculation.
    gross_margin = float(costs["gross_margin_on_goods"])
    packaging_cost = float(costs["packaging_cost_per_order"])

    orders["net_revenue"] = (
        gross_margin * (
            orders["gmv"] + orders["refund_gmv"] - orders["discount"].fillna(0)
        )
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
except Exception as e:
    st.error(f"Could not load project data: {e}")
    st.stop()

# --------------------------------------------------
# FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

delivered = orders[
    orders["status"].astype(str).str.upper().eq("DELIVERED")
].copy()

delivered = delivered[
    delivered["created_at_ist"] >= LAUNCH_DATE
].copy()

city_options = ["All"] + sorted(delivered["city"].dropna().unique().tolist())
selected_city = st.sidebar.selectbox("City", city_options)

band_options = ["All", "Night (00:00–03:59)", "Day (04:00–23:59)"]
selected_band = st.sidebar.selectbox("Hour band", band_options)

week_options = ["All"] + sorted(delivered["week"].dropna().unique().tolist())
selected_week = st.sidebar.selectbox("Week", week_options)

group_options = ["All", "control", "free_delivery"]
selected_group = st.sidebar.selectbox("Experiment group", group_options)

filtered = delivered.copy()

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

# --------------------------------------------------
# KPI METRICS
# --------------------------------------------------

st.header("Business Performance")

total_orders = len(filtered)
total_gmv = filtered["gmv"].sum()
aov = filtered["gmv"].mean() if total_orders else 0
on_time = (
    (filtered["delivered_minutes"] <= filtered["promised_minutes"]).mean() * 100
    if total_orders else 0
)

variable_cm = filtered["variable_cm"].sum()
cm_per_order = variable_cm / total_orders if total_orders else 0

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Gross GMV", f"₹{total_gmv:,.0f}")
c3.metric("AOV", f"₹{aov:,.2f}")
c4.metric("On-time Delivery", f"{on_time:.2f}%")
c5.metric("Variable CM / Order", f"₹{cm_per_order:,.2f}")

st.divider()

# --------------------------------------------------
# NIGHT VS DAY
# --------------------------------------------------

st.header("Night vs Day Performance")

band_summary = (
    filtered.groupby(
        filtered["is_night"].map({True: "Night", False: "Day"})
    )
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        avg_order_value=("gmv", "mean"),
        variable_cm=("variable_cm", "sum"),
        avg_variable_cm=("variable_cm", "mean"),
        on_time_pct=(
            "delivered_minutes",
            lambda x: (
                x <= filtered.loc[x.index, "promised_minutes"]
            ).mean() * 100
        )
    )
    .reset_index(names="hour_band")
)

if not band_summary.empty:
    st.dataframe(
        band_summary.round(2),
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        band_summary,
        x="hour_band",
        y="orders",
        color="hour_band",
        title="Delivered Orders: Night vs Day",
        text_auto=True
    )
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# CITY PERFORMANCE
# --------------------------------------------------

st.header("City-wise Performance")

city_summary = (
    filtered.groupby("city")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        aov=("gmv", "mean"),
        variable_cm=("variable_cm", "sum"),
        cm_per_order=("variable_cm", "mean")
    )
    .reset_index()
)

if not city_summary.empty:
    st.dataframe(
        city_summary.round(2),
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        city_summary,
        x="city",
        y="variable_cm",
        color="city",
        title="Variable Contribution Margin by City",
        text_auto=".2s"
    )
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# WEEKLY PERFORMANCE
# --------------------------------------------------

st.header("Weekly Performance")

weekly = (
    filtered.groupby("week")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        variable_cm=("variable_cm", "sum")
    )
    .reset_index()
    .sort_values("week")
)

if not weekly.empty:
    fig = px.line(
        weekly,
        x="week",
        y="orders",
        markers=True,
        title="Weekly Delivered Orders"
    )
    st.plotly_chart(fig, use_container_width=True)

    fig = px.line(
        weekly,
        x="week",
        y="variable_cm",
        markers=True,
        title="Weekly Variable Contribution Margin"
    )
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# EXPERIMENT PERFORMANCE
# --------------------------------------------------

st.header("Free Delivery Experiment")

experiment_orders = delivered[
    delivered["is_night"]
].copy()

experiment_orders = experiment_orders[
    experiment_orders["experiment_group"].isin(
        ["control", "free_delivery"]
    )
]

experiment_summary = (
    experiment_orders.groupby("experiment_group")
    .agg(
        night_orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        aov=("gmv", "mean"),
        variable_cm=("variable_cm", "sum"),
        converted_users=("customer_id", "nunique")
    )
    .reset_index()
)

user_counts = assignments.groupby("experiment_group")[
    "customer_id"
].nunique()

if not experiment_summary.empty:
    experiment_summary["assigned_users"] = (
        experiment_summary["experiment_group"].map(user_counts)
    )

    experiment_summary["orders_per_assigned_user"] = (
        experiment_summary["night_orders"]
        / experiment_summary["assigned_users"]
    )

    experiment_summary["conversion_pct"] = (
        experiment_summary["converted_users"]
        / experiment_summary["assigned_users"] * 100
    )

    experiment_summary["variable_cm_per_assigned_user"] = (
        experiment_summary["variable_cm"]
        / experiment_summary["assigned_users"]
    )

    st.dataframe(
        experiment_summary.round(3),
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        experiment_summary,
        x="experiment_group",
        y="orders_per_assigned_user",
        color="experiment_group",
        title="Night Orders per Assigned User",
        text_auto=".3f"
    )
    st.plotly_chart(fig, use_container_width=True)

    fig = px.bar(
        experiment_summary,
        x="experiment_group",
        y="variable_cm_per_assigned_user",
        color="experiment_group",
        title="Variable CM per Assigned User",
        text_auto=".2f"
    )
    st.plotly_chart(fig, use_container_width=True)

# Individual order-level records are intentionally not displayed.

st.caption(
    "Zippto Night Owl | Analysis uses cleaned delivered orders since "
    "September 28, 2026. Experiment margin excludes fixed night-store costs."
)
