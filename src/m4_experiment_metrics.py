
import pandas as pd
import numpy as np
from scipy.stats import ttest_ind, chi2_contingency
from statsmodels.stats.proportion import proportions_ztest

# --------------------------------------------------
# 1. LOAD DATA
# --------------------------------------------------

assignment = pd.read_csv("data/raw/experiment_assignment.csv")
orders = pd.read_csv("data/processed/orders_cleaned.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# --------------------------------------------------
# 2. SELECT DELIVERED NIGHT ORDERS
# --------------------------------------------------

delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch)
].copy()

delivered["hour"] = delivered["created_at_ist"].dt.hour

night = delivered[
    delivered["hour"].between(0, 3)
].copy()

# Attach experiment group
night = night.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

# --------------------------------------------------
# 3. CUSTOMER-LEVEL METRICS
# Include users with zero night orders
# --------------------------------------------------

customer_metrics = assignment[
    ["customer_id", "experiment_group"]
].copy()

counts = (
    night.groupby("customer_id")
    .size()
    .rename("night_orders")
)

customer_metrics = customer_metrics.join(
    counts, on="customer_id"
)

customer_metrics["night_orders"] = (
    customer_metrics["night_orders"].fillna(0)
)

print("\n==============================================")
print("EXPERIMENT BUSINESS METRICS")
print("==============================================")

summary = customer_metrics.groupby("experiment_group").agg(
    assigned_users=("customer_id", "count"),
    users_with_night_orders=(
        "night_orders", lambda x: (x > 0).sum()
    ),
    total_night_orders=("night_orders", "sum"),
    avg_orders_per_user=("night_orders", "mean")
)

summary["night_conversion_pct"] = (
    summary["users_with_night_orders"] /
    summary["assigned_users"] * 100
)

summary["orders_per_converting_user"] = (
    summary["total_night_orders"] /
    summary["users_with_night_orders"]
)

print("\n1. CUSTOMER METRICS")
print(summary.round(4))

# --------------------------------------------------
# 4. STATISTICAL SIGNIFICANCE
# --------------------------------------------------

control = customer_metrics[
    customer_metrics["experiment_group"] == "control"
]["night_orders"]

treatment = customer_metrics[
    customer_metrics["experiment_group"] == "free_delivery"
]["night_orders"]

z, p_conversion = proportions_ztest(
    [
        summary.loc["free_delivery", "users_with_night_orders"],
        summary.loc["control", "users_with_night_orders"]
    ],
    [
        summary.loc["free_delivery", "assigned_users"],
        summary.loc["control", "assigned_users"]
    ]
)

t_stat, p_frequency = ttest_ind(
    treatment, control, equal_var=False
)

print("\n2. SIGNIFICANCE TESTS")
print("Conversion p-value:", round(p_conversion, 5))
print("Order frequency p-value:", round(p_frequency, 5))

# --------------------------------------------------
# 5. ORDER-LEVEL BUSINESS METRICS
# --------------------------------------------------

order_summary = night.groupby("experiment_group").agg(
    night_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    total_discount=("discount", "sum"),
    total_delivery_fee=("delivery_fee", "sum")
)

order_summary["aov"] = (
    order_summary["total_gmv"] /
    order_summary["night_orders"]
)

order_summary["avg_discount_per_order"] = (
    order_summary["total_discount"] /
    order_summary["night_orders"]
)

order_summary["avg_delivery_fee_per_order"] = (
    order_summary["total_delivery_fee"] /
    order_summary["night_orders"]
)

print("\n3. ORDER-LEVEL METRICS")
print(order_summary.round(2))

# --------------------------------------------------
# 6. WEEKLY NOVELTY EFFECT
# --------------------------------------------------

night["week"] = (
    night["created_at_ist"]
    .dt.tz_localize(None)
    .dt.to_period("W")
    .astype(str)
)

weekly_orders = (
    night.groupby(["week", "experiment_group"])
    .size()
    .unstack(fill_value=0)
)

weekly_orders["control_users"] = (
    assignment[assignment["experiment_group"] == "control"]
    .shape[0]
)

weekly_orders["free_delivery_users"] = (
    assignment[assignment["experiment_group"] == "free_delivery"]
    .shape[0]
)

weekly_orders["control_orders_per_user"] = (
    weekly_orders["control"] /
    weekly_orders["control_users"]
)

weekly_orders["free_delivery_orders_per_user"] = (
    weekly_orders["free_delivery"] /
    weekly_orders["free_delivery_users"]
)

weekly_orders["lift_pct"] = (
    (
        weekly_orders["free_delivery_orders_per_user"] /
        weekly_orders["control_orders_per_user"]
    ) - 1
) * 100

print("\n4. WEEKLY NOVELTY ANALYSIS")
print(
    weekly_orders[
        [
            "control",
            "free_delivery",
            "control_orders_per_user",
            "free_delivery_orders_per_user",
            "lift_pct"
        ]
    ].round(4)
)

# --------------------------------------------------
# 7. SAVE RESULTS
# --------------------------------------------------

summary.to_csv("data/processed/m4_customer_metrics.csv")
order_summary.to_csv("data/processed/m4_order_metrics.csv")
weekly_orders.to_csv("data/processed/m4_weekly_metrics.csv")

print("\nResults saved in data/processed/")
print("M4 metrics analysis completed.")