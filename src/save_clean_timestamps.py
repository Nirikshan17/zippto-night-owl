
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "processed"

orders = pd.read_csv(DATA_DIR / "orders_cleaned.csv")

# Identify timestamp sources
legacy_mask = orders["source_system"] == "legacy_pos"
app_mask = orders["source_system"] == "app"

# Create a timezone-aware IST column
orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

# Convert UTC timestamps to IST
orders.loc[legacy_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[legacy_mask, "created_at"],
        utc=True
    ).dt.tz_convert("Asia/Kolkata")
)

# App timestamps are already in IST
orders.loc[app_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[app_mask, "created_at"]
    ).dt.tz_localize("Asia/Kolkata")
)

# Save the updated cleaned dataset
orders.to_csv(DATA_DIR / "orders_cleaned.csv", index=False)

print("IST timestamps saved successfully!")
print("Total orders:", len(orders))
print("Missing IST timestamps:", orders["created_at_ist"].isna().sum())
print("Earliest:", orders["created_at_ist"].min())
print("Latest:", orders["created_at_ist"].max())
