
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "processed"

orders = pd.read_csv(DATA_DIR / "orders_cleaned.csv")

# Create an empty list to store converted timestamps
converted_times = []

for source, timestamp in zip(
    orders["source_system"],
    orders["created_at"]
):
    if source == "legacy_pos":
        # Legacy POS timestamps are UTC
        converted = (
            pd.to_datetime(timestamp, utc=True)
            .tz_convert("Asia/Kolkata")
        )

    elif source == "app":
        # App timestamps are already IST
        converted = (
            pd.to_datetime(timestamp)
            .tz_localize("Asia/Kolkata")
        )

    else:
        converted = pd.NaT

    converted_times.append(converted)

# Store all timestamps in one consistent timezone-aware column
orders["created_at_ist"] = pd.to_datetime(
    converted_times,
    utc=True
).tz_convert("Asia/Kolkata")

print("\nApp rows:",
      (orders["source_system"] == "app").sum())

print("Legacy POS rows:",
      (orders["source_system"] == "legacy_pos").sum())

print("\nMissing converted timestamps:",
      orders["created_at_ist"].isna().sum())

print("\nSample converted timestamps:")

print(
    orders[
        ["source_system", "created_at", "created_at_ist"]
    ].head(10).to_string(index=False)
)

print("\nEarliest IST timestamp:",
      orders["created_at_ist"].min())

print("Latest IST timestamp:",
      orders["created_at_ist"].max())
