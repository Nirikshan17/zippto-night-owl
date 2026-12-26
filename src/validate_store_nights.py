
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
RAW_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders_cleaned.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")

orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

launch_date = pd.Timestamp("2026-09-28").date()
end_date = orders["created_at_ist"].dt.date.max()

orders["order_date"] = orders["created_at_ist"].dt.date

# Only orders since launch, during night hours
night_orders = orders[
    (orders["order_date"] >= launch_date) &
    (orders["order_hour_ist"].between(0, 3))
].copy()

night_stores = stores[
    stores["night_enabled"].astype(str).str.lower() == "true"
].copy()

# Create every expected store-night combination
dates = pd.date_range(launch_date, end_date, freq="D").date

calendar = pd.MultiIndex.from_product(
    [night_stores["store_id"], dates],
    names=["store_id", "order_date"]
).to_frame(index=False)

# Count all night transactions per store-night
counts = (
    night_orders.groupby(["store_id", "order_date"])
    .size()
    .reset_index(name="order_count")
)

store_nights = calendar.merge(
    counts,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["order_count"] = (
    store_nights["order_count"].fillna(0).astype(int)
)

store_nights = store_nights.merge(
    night_stores[["store_id", "city"]],
    on="store_id",
    how="left"
)

print("========== STORE-NIGHT VALIDATION ==========")
print("Launch date:", launch_date)
print("End date:", end_date)
print("Number of dates:", len(dates))
print("Night-enabled stores:", len(night_stores))
print("Expected store-nights:", len(store_nights))

print("\nStore-nights with orders:",
      (store_nights["order_count"] > 0).sum())

print("Store-nights with zero orders:",
      (store_nights["order_count"] == 0).sum())

print("\nNight transactions by city:")
print(
    night_orders.groupby("city").size().to_string()
)

print("\nStore-nights with zero orders by city:")
print(
    store_nights[store_nights["order_count"] == 0]
    .groupby("city").size().to_string()
)

print("\nTotal store-night cost: ₹",
      len(store_nights) * 2300)