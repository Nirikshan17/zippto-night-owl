
import pandas as pd
import json

# =====================================================
# 1. LOAD DATA
# =====================================================

orders = pd.read_csv("data/processed/orders_cleaned.csv")
stores = pd.read_csv("data/raw/stores.csv")
rider_costs = pd.read_csv("data/raw/cost_rider_by_hour.csv")

with open("data/raw/cost_sheet.json", "r") as f:
    costs = json.load(f)

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)

launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

gross_margin = costs["gross_margin_on_goods"]
packaging_cost = costs["packaging_cost_per_order"]
night_store_cost = costs["night_store_cost_per_store_per_night_inr"]

# =====================================================
# 2. DELIVERED ORDERS SINCE LAUNCH
# =====================================================

delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch_date)
].copy()

delivered["order_hour"] = delivered["created_at_ist"].dt.hour

delivered["time_period"] = delivered["order_hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

print("Delivered orders since launch:", len(delivered))

# Calculate delivered-order net revenue
delivered["net_revenue"] = (
    gross_margin * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)

# =====================================================
# 3. REFUND LINKING
# =====================================================

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

# Create a clean lookup table from delivered orders
original_details = delivered[
    ["order_id", "city", "order_hour", "time_period"]
].copy()

original_details = original_details.rename(
    columns={
        "order_id": "original_order_id",
        "city": "original_city",
        "order_hour": "original_hour",
        "time_period": "original_period"
    }
)

# Merge refunds with their original orders
refunds = refunds.merge(
    original_details,
    on="original_order_id",
    how="inner",
    validate="one_to_one"
)

# Explicitly create attribution columns
refunds["city"] = refunds["original_city"]
refunds["order_hour"] = refunds["original_hour"]
refunds["time_period"] = refunds["original_period"]

print("Linked refunds since launch:", len(refunds))
print("Refund DataFrame columns:", refunds.columns.tolist())

print("\nRefunds by period:")
print(refunds["time_period"].value_counts())

# =====================================================
# 4. REFUND NET REVENUE
# =====================================================

refunds["net_revenue"] = (
    gross_margin * (refunds["gmv"] - refunds["discount"])
    + refunds["delivery_fee"]
)

# =====================================================
# 5. COMBINE FINANCIAL TRANSACTIONS
# =====================================================

finance = pd.concat(
    [
        delivered[["city", "time_period", "net_revenue"]],
        refunds[["city", "time_period", "net_revenue"]]
    ],
    ignore_index=True
)

revenue_by_period = finance.groupby(
    "time_period"
)["net_revenue"].sum()

# =====================================================
# 6. RIDER AND PACKAGING COSTS
# =====================================================

delivered = delivered.merge(
    rider_costs,
    left_on="order_hour",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

delivered["variable_cost"] = (
    delivered["rider_cost_per_order"] + packaging_cost
)

variable_by_period = delivered.groupby(
    "time_period"
)["variable_cost"].sum()

orders_by_period = delivered.groupby(
    "time_period"
)["order_id"].count()

# =====================================================
# 7. NIGHT STORE FIXED COSTS
# =====================================================

end_date = pd.Timestamp("2026-11-23").date()

number_of_nights = (
    end_date - launch_date.date()
).days + 1

night_stores = stores[
    stores["night_enabled"]
    .astype(str)
    .str.lower()
    .isin(["true", "1"])
].copy()

night_store_counts = night_stores.groupby(
    "city"
)["store_id"].count()

total_night_stores = len(night_stores)
total_store_nights = total_night_stores * number_of_nights

total_fixed_night_cost = (
    total_store_nights * night_store_cost
)

print("\n========== STORE NIGHT COST ==========")
print("Number of nights:", number_of_nights)
print("Night-enabled stores:", total_night_stores)
print("Total store-nights:", total_store_nights)
print("Total fixed night cost:", total_fixed_night_cost)

# =====================================================
# 8. OVERALL CONTRIBUTION MARGIN
# =====================================================

print("\n========== OVERALL CONTRIBUTION MARGIN ==========")

for period in ["Night", "Day"]:

    revenue = revenue_by_period.get(period, 0)
    variable = variable_by_period.get(period, 0)

    fixed = (
        total_fixed_night_cost if period == "Night" else 0
    )

    order_count = orders_by_period.get(period, 0)

    contribution = revenue - variable - fixed

    margin_per_order = (
        contribution / order_count if order_count else 0
    )

    print(f"\n{period}")
    print("Net revenue:", round(revenue, 2))
    print("Rider + packaging:", round(variable, 2))
    print("Fixed store cost:", round(fixed, 2))
    print("Contribution margin:", round(contribution, 2))
    print("Delivered orders:", order_count)
    print("Contribution margin/order:", round(margin_per_order, 2))

# =====================================================
# 9. CITY-WISE NIGHT CONTRIBUTION MARGIN
# =====================================================

night_revenue = finance[
    finance["time_period"] == "Night"
].groupby("city")["net_revenue"].sum()

night_variable = delivered[
    delivered["time_period"] == "Night"
].groupby("city")["variable_cost"].sum()

night_orders = delivered[
    delivered["time_period"] == "Night"
].groupby("city")["order_id"].count()

city_results = []

for city in sorted(delivered["city"].unique()):

    revenue = night_revenue.get(city, 0)
    variable = night_variable.get(city, 0)
    order_count = night_orders.get(city, 0)

    store_count = night_store_counts.get(city, 0)

    fixed = (
        store_count * number_of_nights * night_store_cost
    )

    contribution = revenue - variable - fixed

    margin_per_order = (
        contribution / order_count if order_count else 0
    )

    city_results.append({
        "city": city,
        "night_orders": order_count,
        "net_revenue": revenue,
        "variable_cost": variable,
        "fixed_store_cost": fixed,
        "contribution_margin": contribution,
        "contribution_margin_per_order": margin_per_order
    })

city_df = pd.DataFrame(city_results).sort_values(
    "contribution_margin_per_order"
)

print("\n========== CITY-WISE NIGHT CONTRIBUTION MARGIN ==========")
print(city_df.round(2).to_string(index=False))

city_df.to_csv(
    "data/processed/night_city_margin.csv",
    index=False
)

print("\nSaved: data/processed/night_city_margin.csv")

# =====================================================
# 10. FINAL VALIDATION
# =====================================================

print("\n========== FINAL VALIDATION ==========")
print("Delivered orders:", len(delivered))
print("Linked refunds:", len(refunds))
print("Financial transactions:", len(finance))
print("Night orders:", orders_by_period.get("Night", 0))
print("Day orders:", orders_by_period.get("Day", 0))
