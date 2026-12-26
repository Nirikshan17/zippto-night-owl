
import pandas as pd
import numpy as np
from scipy.stats import ttest_ind

# ==========================================
# 1. LOAD DATA
# ==========================================

assignment = pd.read_csv("data/raw/experiment_assignment.csv")

orders = pd.read_csv("data/processed/orders_cleaned.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Cost assumptions
gross_margin = 0.22
packaging_cost = 7.0
night_rider_cost = 58.0

# ==========================================
# 2. IDENTIFY DELIVERED NIGHT ORDERS
# ==========================================

delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch)
].copy()

delivered["hour"] = delivered["created_at_ist"].dt.hour

night_orders = delivered[
    delivered["hour"].between(0, 3)
].copy()

# Attach experiment group
night_orders = night_orders.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Calculate revenue and variable costs
night_orders["net_revenue"] = (
    gross_margin *
    (night_orders["gmv"] - night_orders["discount"])
    + night_orders["delivery_fee"]
)

night_orders["variable_cost"] = (
    night_rider_cost + packaging_cost
)

night_orders["contribution_before_refunds"] = (
    night_orders["net_revenue"] -
    night_orders["variable_cost"]
)

# ==========================================
# 3. LINK REFUNDS TO ORIGINAL NIGHT ORDERS
# ==========================================

night_orders["base_order_id"] = (
    night_orders["order_id"].astype(str)
)

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["base_order_id"] = (
    refunds["order_id"]
    .astype(str)
    .str.replace(r"-R$", "", regex=True)
)

# Link refunds to original night orders
refunds = refunds.merge(
    night_orders[
        ["order_id", "customer_id", "experiment_group"]
    ],
    left_on="base_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original"),
    validate="many_to_one"
)

# Keep one clear customer_id column
refunds["customer_id"] = refunds["customer_id_original"]

# Calculate signed refund revenue
refunds["refund_revenue"] = (
    gross_margin *
    (refunds["gmv"] - refunds["discount"])
    + refunds["delivery_fee"]
)

print("Linked refund rows:", len(refunds))

# ==========================================
# 4. CUSTOMER-LEVEL CONTRIBUTION
# ==========================================

customer_economics = assignment[
    ["customer_id", "experiment_group"]
].copy()

delivered_economics = (
    night_orders.groupby("customer_id")
    .agg(
        delivered_orders=("order_id", "count"),
        revenue=("net_revenue", "sum"),
        variable_cost=("variable_cost", "sum")
    )
)

refund_economics = (
    refunds.groupby("customer_id")
    ["refund_revenue"].sum()
    .rename("refund_revenue")
)

customer_economics = customer_economics.join(
    delivered_economics, on="customer_id"
)

customer_economics = customer_economics.join(
    refund_economics, on="customer_id"
)

for col in [
    "delivered_orders",
    "revenue",
    "variable_cost",
    "refund_revenue"
]:
    customer_economics[col] = (
        customer_economics[col].fillna(0)
    )

customer_economics["total_net_revenue"] = (
    customer_economics["revenue"] +
    customer_economics["refund_revenue"]
)

customer_economics["variable_contribution"] = (
    customer_economics["total_net_revenue"] -
    customer_economics["variable_cost"]
)

# ==========================================
# 5. COMPARE EXPERIMENT GROUPS
# ==========================================

summary = customer_economics.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "count"),
    delivered_night_orders=("delivered_orders", "sum"),
    net_revenue=("total_net_revenue", "sum"),
    variable_cost=("variable_cost", "sum"),
    variable_contribution=("variable_contribution", "sum"),
    avg_contribution_per_user=("variable_contribution", "mean")
)

summary["contribution_per_order"] = (
    summary["variable_contribution"] /
    summary["delivered_night_orders"]
)

summary["contribution_per_assigned_user"] = (
    summary["variable_contribution"] /
    summary["assigned_users"]
)

print("\n==============================================")
print("EXPERIMENT CONTRIBUTION MARGIN")
print("==============================================")

print("\n1. GROUP ECONOMICS")
print(summary.round(2))

# ==========================================
# 6. STATISTICAL TEST FOR CONTRIBUTION
# ==========================================

control = customer_economics[
    customer_economics["experiment_group"] == "control"
]["variable_contribution"]

treatment = customer_economics[
    customer_economics["experiment_group"] == "free_delivery"
]["variable_contribution"]

test = ttest_ind(
    treatment,
    control,
    equal_var=False
)

print("\n2. CONTRIBUTION SIGNIFICANCE TEST")
print("Mean difference per assigned user:",
      round(treatment.mean() - control.mean(), 4))
print("Welch t-statistic:", round(test.statistic, 4))
print("P-value:", test.pvalue)

# ==========================================
# 7. FIXED NIGHT STORE COST
# ==========================================

fixed_store_cost = 16 * 57 * 2300

print("\n3. SHARED FIXED NIGHT STORE COST")
print("Night-enabled stores:", 16)
print("Night dates:", 57)
print("Total store-night cost: Rs.", fixed_store_cost)

overall_variable_contribution = (
    customer_economics["variable_contribution"].sum()
)

overall_contribution_after_fixed = (
    overall_variable_contribution - fixed_store_cost
)

print(
    "Overall contribution after fixed store cost: Rs.",
    round(overall_contribution_after_fixed, 2)
)

# ==========================================
# 8. SAVE RESULTS
# ==========================================

summary.to_csv(
    "data/processed/m4_contribution_summary.csv"
)

customer_economics.to_csv(
    "data/processed/m4_customer_economics.csv",
    index=False
)

print("\nM4 economics analysis completed.")