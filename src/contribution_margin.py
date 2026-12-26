
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
RAW_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders_cleaned.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")
rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

# Convert timestamps to IST
orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

# Project launch date
launch_date = pd.Timestamp("2026-09-28").date()

# Keep transactions from launch onwards
orders["order_date"] = orders["created_at_ist"].dt.date
orders = orders[orders["order_date"] >= launch_date].copy()

# Calculate revenue using the provided cost sheet
gross_margin = 0.22
packaging_cost = 7.0
night_store_cost = 2300.0

orders["net_revenue"] = (
    gross_margin * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

# Add rider cost based on order hour
rider_cost_map = dict(
    zip(rider_costs["hour"], rider_costs["rider_cost_per_order"])
)

orders["rider_cost"] = orders["order_hour_ist"].map(rider_cost_map)

# Apply rider and packaging costs only to delivered orders
delivered = orders["status"] == "DELIVERED"

orders["variable_cost"] = 0.0
orders.loc[delivered, "variable_cost"] = (
    orders.loc[delivered, "rider_cost"] + packaging_cost
)

# Calculate total night store cost for every store-night
night_stores = stores[stores["night_enabled"] == True].copy()

end_date = orders["order_date"].max()
night_dates = pd.date_range(launch_date, end_date, freq="D")

total_store_nights = len(night_stores) * len(night_dates)
total_night_store_cost = total_store_nights * night_store_cost

print("========== STORE NIGHT COST ==========")
print("Night-enabled stores:", len(night_stores))
print("Night dates:", len(night_dates))
print("Total store-nights:", total_store_nights)
print("Total night store cost: ₹", total_night_store_cost)

# Allocate fixed store cost by city
city_store_counts = (
    night_stores.groupby("city")["store_id"].nunique()
)

city_fixed_cost = (
    city_store_counts * len(night_dates) * night_store_cost
).to_dict()

# Calculate night/day contribution margin
results = []

for period in ["Night", "Day"]:
    group = orders[orders["time_period"] == period]

    delivered_group = group[group["status"] == "DELIVERED"]

    revenue = group["net_revenue"].sum()
    variable_cost = group["variable_cost"].sum()

    fixed_cost = (
        total_night_store_cost if period == "Night" else 0
    )

    total_margin = revenue - variable_cost - fixed_cost
    delivered_count = len(delivered_group)

    margin_per_order = (
        total_margin / delivered_count
        if delivered_count > 0 else 0
    )

    results.append({
        "period": period,
        "net_revenue": revenue,
        "variable_cost": variable_cost,
        "night_store_cost": fixed_cost,
        "total_contribution_margin": total_margin,
        "delivered_orders": delivered_count,
        "contribution_margin_per_order": margin_per_order
    })

summary = pd.DataFrame(results)

print("\n========== NIGHT VS DAY ==========")
print(summary.to_string(index=False))

# City-level night contribution margin
city_results = []

for city in sorted(orders["city"].unique()):
    group = orders[
        (orders["city"] == city) &
        (orders["time_period"] == "Night")
    ]

    delivered_group = group[group["status"] == "DELIVERED"]

    revenue = group["net_revenue"].sum()
    variable_cost = group["variable_cost"].sum()
    fixed_cost = city_fixed_cost.get(city, 0)

    total_margin = revenue - variable_cost - fixed_cost
    delivered_count = len(delivered_group)

    margin_per_order = (
        total_margin / delivered_count
        if delivered_count > 0 else 0
    )

    city_results.append({
        "city": city,
        "net_revenue": revenue,
        "variable_cost": variable_cost,
        "night_store_cost": fixed_cost,
        "total_contribution_margin": total_margin,
        "delivered_night_orders": delivered_count,
        "contribution_margin_per_order": margin_per_order
    })

city_summary = pd.DataFrame(city_results)
city_summary = city_summary.sort_values(
    "contribution_margin_per_order"
)

print("\n========== CITY NIGHT CONTRIBUTION MARGIN ==========")
print(city_summary.to_string(index=False))

# Save outputs
summary.to_csv(DATA_DIR / "contribution_margin_summary.csv", index=False)
city_summary.to_csv(DATA_DIR / "city_night_contribution_margin.csv", index=False)

print("\nSaved contribution margin reports successfully!")