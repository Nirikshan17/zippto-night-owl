
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "processed"

orders = pd.read_csv(DATA_DIR / "orders_cleaned.csv")

# Read the saved timestamps and convert them to IST
orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

# Extract the hour in IST
orders["order_hour_ist"] = orders["created_at_ist"].dt.hour

# Classify night orders: 00:00 to before 04:00
orders["is_night"] = orders["order_hour_ist"].between(0, 3)

# Add readable labels
orders["time_period"] = orders["is_night"].map({
    True: "Night",
    False: "Day"
})

# Save updated dataset
orders.to_csv(DATA_DIR / "orders_cleaned.csv", index=False)

print("========== NIGHT ORDER REPORT ==========")
print("Total orders:", len(orders))

print("\nOrders by hour:")
print(orders["order_hour_ist"].value_counts().sort_index())

print("\nNight vs Day:")
print(orders["time_period"].value_counts())

print("\nMissing hour values:", orders["order_hour_ist"].isna().sum())