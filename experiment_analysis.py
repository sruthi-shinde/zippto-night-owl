
import pandas as pd
import numpy as np
import json
from pathlib import Path
from scipy import stats

folder = Path(__file__).parent

# --------------------------------------------------
# 1. LOAD DATA
# --------------------------------------------------
orders = pd.read_csv(folder / "cleaned_orders.csv")
assignments = pd.read_csv(folder / "experiment_assignment.csv")
rider_costs = pd.read_csv(folder / "cost_rider_by_hour.csv")

with open(folder / "cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# --------------------------------------------------
# 2. CHECK EXPERIMENT ASSIGNMENTS
# --------------------------------------------------
assignments["experiment_group"] = (
    assignments["experiment_group"]
    .astype(str).str.strip().str.lower()
)

print("========== EXPERIMENT GROUP CHECK ==========")
print(assignments["experiment_group"].value_counts())
print("Total assigned users:", assignments["customer_id"].nunique())

if assignments["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer assignments found.")

groups = set(assignments["experiment_group"].unique())

if groups != {"free_delivery", "control"}:
    raise ValueError(f"Unexpected experiment groups: {groups}")

# --------------------------------------------------
# 3. FILTER NIGHT DELIVERED ORDERS SINCE LAUNCH
# --------------------------------------------------
delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch_date)
].copy()

delivered["hour"] = delivered["created_at_ist"].dt.hour

# Experiment is specifically about the midnight-to-4 AM offer
delivered = delivered[
    (delivered["hour"] >= 0) &
    (delivered["hour"] < 4)
].copy()

delivered["week_start"] = (
    delivered["created_at_ist"].dt.strftime("%G-W%V")
)

print("\nNight delivered orders used in experiment:", len(delivered))

# --------------------------------------------------
# 4. LINK REFUNDS TO ORIGINAL ORDERS
# --------------------------------------------------
refunds = orders[orders["status"] == "REFUNDED"].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

refund_totals = (
    refunds.groupby("original_order_id")["gmv"].sum()
)

delivered["refund_gmv"] = (
    delivered["order_id"].map(refund_totals).fillna(0)
)

# --------------------------------------------------
# 5. CALCULATE ORDER-LEVEL METRICS
# --------------------------------------------------
gross_margin = cost_sheet["gross_margin_on_goods"]
packaging_cost = cost_sheet["packaging_cost_per_order"]

delivered = delivered.merge(
    rider_costs,
    on="hour",
    how="left"
)

if delivered["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for one or more order hours.")

delivered["net_revenue"] = (
    gross_margin *
    (
        delivered["gmv"]
        + delivered["refund_gmv"]
        - delivered["discount"]
    )
    + delivered["delivery_fee"]
)

delivered["variable_cm"] = (
    delivered["net_revenue"]
    - delivered["rider_cost_per_order"]
    - packaging_cost
)

# --------------------------------------------------
# 6. JOIN ORDERS TO ALL ASSIGNED USERS
# --------------------------------------------------
experiment_orders = delivered.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Preserve users with zero night orders
user_metrics = assignments[
    ["customer_id", "experiment_group"]
].copy()

user_order_metrics = experiment_orders.groupby("customer_id").agg(
    order_count=("order_id", "nunique"),
    total_gmv=("gmv", "sum"),
    total_variable_cm=("variable_cm", "sum")
).reset_index()

user_metrics = user_metrics.merge(
    user_order_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

user_metrics[
    ["order_count", "total_gmv", "total_variable_cm"]
] = user_metrics[
    ["order_count", "total_gmv", "total_variable_cm"]
].fillna(0)

user_metrics["converted"] = (
    user_metrics["order_count"] > 0
).astype(int)

# --------------------------------------------------
# 7. GROUP-LEVEL SUMMARY
# --------------------------------------------------
summary = user_metrics.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    converted_users=("converted", "sum"),
    total_orders=("order_count", "sum"),
    total_gmv=("total_gmv", "sum"),
    total_variable_cm=("total_variable_cm", "sum")
)

summary["conversion_rate_pct"] = (
    summary["converted_users"] / summary["assigned_users"] * 100
)

summary["orders_per_assigned_user"] = (
    summary["total_orders"] / summary["assigned_users"]
)

summary["aov"] = (
    summary["total_gmv"] /
    summary["total_orders"].replace(0, np.nan)
)

summary["variable_cm_per_assigned_user"] = (
    summary["total_variable_cm"] / summary["assigned_users"]
)

print("\n========== NIGHT EXPERIMENT GROUP PERFORMANCE ==========")
print(summary.round(4))

# --------------------------------------------------
# 8. STATISTICAL TESTS AND CONFIDENCE INTERVALS
# --------------------------------------------------
control = user_metrics[
    user_metrics["experiment_group"] == "control"
].copy()

treatment = user_metrics[
    user_metrics["experiment_group"] == "free_delivery"
].copy()


def welch_comparison(treatment_values, control_values):
    """Difference in means, Welch t-test and 95% confidence interval."""

    treatment_values = np.asarray(treatment_values, dtype=float)
    control_values = np.asarray(control_values, dtype=float)

    difference = treatment_values.mean() - control_values.mean()

    var_t = treatment_values.var(ddof=1)
    var_c = control_values.var(ddof=1)

    se = np.sqrt(
        var_t / len(treatment_values)
        + var_c / len(control_values)
    )

    df_num = (
        var_t / len(treatment_values)
        + var_c / len(control_values)
    ) ** 2

    df_den = (
        (var_t / len(treatment_values)) ** 2
        / (len(treatment_values) - 1)
        + (var_c / len(control_values)) ** 2
        / (len(control_values) - 1)
    )

    degrees_freedom = df_num / df_den

    critical_value = stats.t.ppf(0.975, degrees_freedom)

    ci_low = difference - critical_value * se
    ci_high = difference + critical_value * se

    test = stats.ttest_ind(
        treatment_values,
        control_values,
        equal_var=False
    )

    return difference, ci_low, ci_high, test.pvalue


# Conversion comparison
n_t = len(treatment)
n_c = len(control)

p_t = treatment["converted"].mean()
p_c = control["converted"].mean()

conversion_difference = p_t - p_c

conversion_se = np.sqrt(
    p_t * (1 - p_t) / n_t
    + p_c * (1 - p_c) / n_c
)

conversion_ci_low = conversion_difference - 1.96 * conversion_se
conversion_ci_high = conversion_difference + 1.96 * conversion_se

conversion_z = (
    conversion_difference / conversion_se
    if conversion_se > 0 else 0
)

conversion_pvalue = 2 * stats.norm.sf(abs(conversion_z))

# Orders per assigned user
order_diff = welch_comparison(
    treatment["order_count"],
    control["order_count"]
)

# Variable CM per assigned user
cm_diff = welch_comparison(
    treatment["total_variable_cm"],
    control["total_variable_cm"]
)

# AOV among night delivered orders
treatment_orders = experiment_orders[
    experiment_orders["experiment_group"] == "free_delivery"
]

control_orders = experiment_orders[
    experiment_orders["experiment_group"] == "control"
]

aov_diff = welch_comparison(
    treatment_orders["gmv"],
    control_orders["gmv"]
)

print("\n========== EXPERIMENT LIFT AND SIGNIFICANCE ==========")

print("\nConversion difference (percentage points):",
      round(conversion_difference * 100, 3))

print("Conversion 95% CI:",
      round(conversion_ci_low * 100, 3),
      "to",
      round(conversion_ci_high * 100, 3))

print("Conversion p-value:", round(conversion_pvalue, 6))

print("\nOrders per assigned user difference:", round(order_diff[0], 4))
print("Orders/user 95% CI:", round(order_diff[1], 4), "to", round(order_diff[2], 4))
print("Orders/user p-value:", round(order_diff[3], 6))

print("\nVariable CM per assigned user difference (₹):", round(cm_diff[0], 2))
print("CM/user 95% CI:", round(cm_diff[1], 2), "to", round(cm_diff[2], 2))
print("CM/user p-value:", round(cm_diff[3], 6))

print("\nAOV difference (₹):", round(aov_diff[0], 2))
print("AOV 95% CI:", round(aov_diff[1], 2), "to", round(aov_diff[2], 2))
print("AOV p-value:", round(aov_diff[3], 6))

# --------------------------------------------------
# 9. WEEKLY NOVELTY ANALYSIS
# --------------------------------------------------
# Use all assigned users as the denominator each week.
# Zero-order weeks are retained as zero, not dropped.

experiment_start = launch_date
experiment_end = orders["created_at_ist"].max().normalize()

# Normalize timezone labels before generating weekly dates
experiment_start_naive = experiment_start.tz_localize(None)
experiment_end_naive = experiment_end.tz_localize(None)

week_dates = pd.date_range(
    start=experiment_start_naive.normalize(),
    end=experiment_end_naive,
    freq="W-MON"
)

# Use the ISO week of each order
weekly_orders = experiment_orders.groupby(
    ["week_start", "experiment_group"]
).agg(
    weekly_orders=("order_id", "nunique")
).reset_index()

weekly_pivot = weekly_orders.pivot(
    index="week_start",
    columns="experiment_group",
    values="weekly_orders"
).fillna(0)

weekly_pivot["control"] = (
    weekly_pivot["control"] / len(control)
)

weekly_pivot["free_delivery"] = (
    weekly_pivot["free_delivery"] / len(treatment)
)

weekly_pivot["lift_pct"] = np.where(
    weekly_pivot["control"] > 0,
    (
        weekly_pivot["free_delivery"]
        / weekly_pivot["control"] - 1
    ) * 100,
    np.nan
)

print("\n========== WEEKLY NOVELTY ANALYSIS ==========")
print(weekly_pivot.round(4))

# --------------------------------------------------
# 10. RANDOMIZATION BALANCE CHECK
# --------------------------------------------------
balance = assignments.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique")
)

balance["share_pct"] = (
    balance["assigned_users"]
    / balance["assigned_users"].sum() * 100
)

print("\n========== RANDOMIZATION GROUP SIZE CHECK ==========")
print(balance.round(2))

# --------------------------------------------------
# 11. SAVE OUTPUTS
# --------------------------------------------------
summary.to_csv(folder / "experiment_group_summary.csv")

weekly_pivot.to_csv(
    folder / "experiment_weekly_analysis.csv"
)

user_metrics.to_csv(
    folder / "experiment_user_metrics.csv",
    index=False
)

print("\nSaved:")
print("experiment_group_summary.csv")
print("experiment_weekly_analysis.csv")
print("experiment_user_metrics.csv")

print("\nEXPERIMENT ANALYSIS COMPLETE")
