
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
DATA_DIR = PROJECT_DIR / "data" / "processed"

raw = pd.read_csv(RAW_DIR / "orders.csv")
clean = pd.read_csv(DATA_DIR / "orders_cleaned.csv")

# Check whether an order ID appears with multiple statuses
status_counts = raw.groupby("order_id")["status"].nunique()

print("\nOrder IDs with multiple statuses:")
print((status_counts > 1).sum())

# Check refund IDs that also appear as delivered order IDs
delivered_ids = set(
    raw.loc[raw["status"] == "DELIVERED", "order_id"]
)

refund_ids = set(
    raw.loc[raw["status"] == "REFUNDED", "order_id"]
)

print("\nRaw refund rows:", (raw["status"] == "REFUNDED").sum())
print("Unique refund order IDs:", len(refund_ids))
print("Refund IDs also appearing as delivered:", len(refund_ids & delivered_ids))

# Compare raw and cleaned refund counts
print("\nCleaned refund rows:", (clean["status"] == "REFUNDED").sum())
print("Cleaned unique order IDs:", clean["order_id"].nunique())

# Show examples where an ID has multiple statuses
multi_status_ids = status_counts[status_counts > 1].index[:10]

print("\nExamples of order IDs with multiple statuses:")
print(
    raw[raw["order_id"].isin(multi_status_ids)]
    [["order_id", "status", "gmv", "created_at", "source_system"]]
    .sort_values("order_id")
    .to_string(index=False)
)