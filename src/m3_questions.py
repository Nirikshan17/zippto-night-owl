
import pandas as pd
import duckdb
import json

# ============================================================
# 1. LOAD DATA
# ============================================================

orders = pd.read_csv("data/processed/orders_cleaned.csv")
raw_orders = pd.read_csv("data/raw/orders.csv")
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

number_of_nights = 57

# ============================================================
# 2. PREPARE DELIVERED ORDERS
# ============================================================

delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch_date)
].copy()

delivered["order_hour"] = delivered["created_at_ist"].dt.hour

delivered["time_period"] = delivered["order_hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

delivered["net_revenue"] = (
    gross_margin * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)

# ============================================================
# 3. LINK REFUNDS TO ORIGINAL DELIVERED ORDERS
# ============================================================

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

original_details = delivered[
    ["order_id", "city", "order_hour", "time_period"]
].rename(columns={
    "order_id": "original_order_id",
    "city": "original_city",
    "order_hour": "original_hour",
    "time_period": "original_period"
})

refunds = refunds.merge(
    original_details,
    on="original_order_id",
    how="inner",
    validate="one_to_one"
)

refunds["city"] = refunds["original_city"]
refunds["order_hour"] = refunds["original_hour"]
refunds["time_period"] = refunds["original_period"]

refunds["net_revenue"] = (
    gross_margin * (refunds["gmv"] - refunds["discount"])
    + refunds["delivery_fee"]
)

# ============================================================
# 4. PREPARE FINANCIAL TRANSACTIONS
# ============================================================

finance = pd.concat([
    delivered[["city", "time_period", "net_revenue"]],
    refunds[["city", "time_period", "net_revenue"]]
], ignore_index=True)

# ============================================================
# 5. RIDER AND PACKAGING COSTS
# ============================================================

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

# ============================================================
# 6. NIGHT STORE FIXED COSTS
# ============================================================

night_stores = stores[
    stores["night_enabled"].astype(str).str.lower().isin(["true", "1"])
].copy()

night_store_counts = night_stores.groupby("city")["store_id"].count()

total_night_stores = len(night_stores)
total_store_nights = total_night_stores * number_of_nights

total_fixed_night_cost = (
    total_store_nights * night_store_cost
)

# ============================================================
# 7. DUCKDB CONNECTION
# ============================================================

con = duckdb.connect()

con.register("orders_df", orders)

con.execute("""
CREATE VIEW orders AS
SELECT * FROM orders_df;
""")

# ============================================================
# QUESTION 1: DELIVERED ORDERS SINCE LAUNCH
# ============================================================

q1 = con.execute("""
SELECT COUNT(*) AS delivered_orders
FROM orders
WHERE status = 'DELIVERED'
AND CAST(created_at_ist AS TIMESTAMPTZ)
    >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30';
""").df()

# ============================================================
# QUESTION 2: NET GMV BY CITY
# ============================================================

q2 = con.execute("""
WITH delivered AS (
    SELECT order_id, city, gmv
    FROM orders
    WHERE status = 'DELIVERED'
    AND CAST(created_at_ist AS TIMESTAMPTZ)
        >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),
refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS original_order_id,
        gmv AS refund_gmv
    FROM orders
    WHERE status = 'REFUNDED'
)
SELECT
    d.city,
    ROUND(
        SUM(d.gmv) + COALESCE(SUM(r.refund_gmv), 0),
        2
    ) AS net_gmv
FROM delivered d
LEFT JOIN refunds r
    ON d.order_id = r.original_order_id
GROUP BY d.city
ORDER BY net_gmv DESC;
""").df()

# ============================================================
# QUESTION 3: NIGHT ORDER SHARE
# ============================================================

q3 = con.execute("""
SELECT
    COUNT(*) FILTER (WHERE is_night = TRUE) AS night_orders,
    COUNT(*) AS total_delivered_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_night = TRUE)
        / COUNT(*), 2
    ) AS night_order_share_pct
FROM orders
WHERE status = 'DELIVERED'
AND CAST(created_at_ist AS TIMESTAMPTZ)
    >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30';
""").df()

# ============================================================
# QUESTION 4: AOV NIGHT VS DAY
# ============================================================

q4 = con.execute("""
SELECT
    time_period,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv) / COUNT(*), 2) AS aov
FROM orders
WHERE status = 'DELIVERED'
AND CAST(created_at_ist AS TIMESTAMPTZ)
    >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY time_period
ORDER BY time_period;
""").df()

# ============================================================
# QUESTION 5: ON-TIME DELIVERY PERCENTAGE
# ============================================================

q5 = con.execute("""
SELECT
    time_period,
    COUNT(*) AS delivered_orders,
    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / COUNT(*), 2
    ) AS on_time_pct
FROM orders
WHERE status = 'DELIVERED'
AND CAST(created_at_ist AS TIMESTAMPTZ)
    >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY time_period
ORDER BY time_period;
""").df()

# ============================================================
# QUESTION 6: CONTRIBUTION MARGIN NIGHT VS DAY
# ============================================================

q6_results = []

for period in ["Night", "Day"]:

    revenue = finance.loc[
        finance["time_period"] == period, "net_revenue"
    ].sum()

    variable = delivered.loc[
        delivered["time_period"] == period, "variable_cost"
    ].sum()

    fixed = total_fixed_night_cost if period == "Night" else 0

    count = len(delivered[delivered["time_period"] == period])

    contribution = revenue - variable - fixed

    q6_results.append({
        "period": period,
        "net_revenue": revenue,
        "variable_cost": variable,
        "fixed_cost": fixed,
        "contribution_margin": contribution,
        "delivered_orders": count,
        "margin_per_order": contribution / count if count else 0
    })

q6 = pd.DataFrame(q6_results)

# ============================================================
# QUESTION 7: CITY WITH WORST NIGHT CONTRIBUTION MARGIN
# ============================================================

night_finance = finance[finance["time_period"] == "Night"]

night_revenue = night_finance.groupby("city")["net_revenue"].sum()

night_variable = delivered[
    delivered["time_period"] == "Night"
].groupby("city")["variable_cost"].sum()

night_orders = delivered[
    delivered["time_period"] == "Night"
].groupby("city")["order_id"].count()

q7_results = []

for city in sorted(delivered["city"].unique()):

    revenue = night_revenue.get(city, 0)
    variable = night_variable.get(city, 0)
    count = night_orders.get(city, 0)

    fixed = (
        night_store_counts.get(city, 0)
        * number_of_nights
        * night_store_cost
    )

    contribution = revenue - variable - fixed

    q7_results.append({
        "city": city,
        "night_orders": count,
        "net_revenue": revenue,
        "variable_cost": variable,
        "fixed_cost": fixed,
        "contribution_margin": contribution,
        "margin_per_order": contribution / count if count else 0
    })

q7 = pd.DataFrame(q7_results).sort_values("margin_per_order")

# ============================================================
# QUESTION 8: NIGHT REPEAT RATE
# ============================================================

night_orders_df = delivered[
    delivered["time_period"] == "Night"
]

customer_night_counts = night_orders_df.groupby(
    "customer_id"
)["order_id"].count()

customers_with_night_orders = len(customer_night_counts)

repeat_night_customers = (
    customer_night_counts >= 2
).sum()

repeat_rate = (
    100 * repeat_night_customers / customers_with_night_orders
    if customers_with_night_orders else 0
)

q8 = pd.DataFrame([{
    "customers_with_night_orders": customers_with_night_orders,
    "repeat_night_customers": repeat_night_customers,
    "night_repeat_rate_pct": repeat_rate
}])

# ============================================================
# QUESTION 9: REFUND RATE NIGHT VS DAY
# ============================================================

q9_results = []

for period in ["Night", "Day"]:

    period_delivered = delivered[
        delivered["time_period"] == period
    ]

    period_refunds = refunds[
        refunds["time_period"] == period
    ]

    delivered_gmv = period_delivered["gmv"].sum()
    refunded_gmv = abs(period_refunds["gmv"].sum())

    refund_rate = (
        100 * refunded_gmv / delivered_gmv
        if delivered_gmv else 0
    )

    q9_results.append({
        "period": period,
        "delivered_gmv": delivered_gmv,
        "refunded_gmv": refunded_gmv,
        "refund_rate_pct": refund_rate
    })

q9 = pd.DataFrame(q9_results)

# ============================================================
# QUESTION 10: DUPLICATE ROWS REMOVED
# ============================================================

q10 = pd.DataFrame([{
    "duplicate_rows_removed": raw_orders["order_id"].duplicated().sum()
}])

# ============================================================
# QUESTION 11: RAW UTC TIMESTAMP ROWS
# ============================================================

q11 = pd.DataFrame([{
    "raw_utc_timestamp_rows": (
        raw_orders["source_system"].astype(str).str.lower()
        == "legacy_pos"
    ).sum()
}])

# ============================================================
# 8. PRINT ALL ANSWERS
# ============================================================

all_questions = [
    (1, q1),
    (2, q2),
    (3, q3),
    (4, q4),
    (5, q5),
    (6, q6),
    (7, q7),
    (8, q8),
    (9, q9),
    (10, q10),
    (11, q11)
]

print("\n" + "=" * 60)
print("ZIPPT0 NIGHT OWL - M3 BUSINESS QUESTIONS")
print("=" * 60)

for number, result in all_questions:
    print(f"\nQUESTION {number}")
    print(result.round(2).to_string(index=False))

# ============================================================
# 9. SAVE RESULTS
# ============================================================

import os

os.makedirs("data/processed", exist_ok=True)

q1.to_csv("data/processed/q1.csv", index=False)
q2.to_csv("data/processed/q2.csv", index=False)
q3.to_csv("data/processed/q3.csv", index=False)
q4.to_csv("data/processed/q4.csv", index=False)
q5.to_csv("data/processed/q5.csv", index=False)
q6.to_csv("data/processed/q6.csv", index=False)
q7.to_csv("data/processed/q7.csv", index=False)
q8.to_csv("data/processed/q8.csv", index=False)
q9.to_csv("data/processed/q9.csv", index=False)
q10.to_csv("data/processed/q10.csv", index=False)
q11.to_csv("data/processed/q11.csv", index=False)

print("\nAll Q1-Q11 results saved in data/processed/")

con.close()
