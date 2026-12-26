
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "processed"

orders = pd.read_csv(DATA_DIR / "orders_cleaned.csv")

orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

orders["order_date"] = orders["created_at_ist"].dt.date

launch_date = pd.Timestamp("2026-09-28").date()

orders = orders[orders["order_date"] >= launch_date].copy()

orders["net_revenue"] = (
    0.22 * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["order_hour_ist"] = orders["created_at_ist"].dt.hour
orders["time_period"] = orders["order_hour_ist"].between(0, 3).map({
    True: "Night",
    False: "Day"
})

print("========== REVENUE BY STATUS ==========")

print(
    orders.groupby("status").agg(
        rows=("order_id", "count"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum")
    ).to_string()
)

print("\n========== STATUS BY NIGHT/DAY ==========")

print(
    orders.groupby(["time_period", "status"]).agg(
        rows=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_revenue=("net_revenue", "sum")
    ).to_string()
)