
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

# Keep only rows with repeated order IDs
duplicates = orders[
    orders.duplicated("order_id", keep=False)
].copy()

# Columns that should normally agree for the same order
important_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]


# Count duplicate groups with conflicting values
for column in important_columns:
    conflicts = (
        duplicates.groupby("order_id")[column]
        .nunique(dropna=False)
        .gt(1)
        .sum()
    )

    print(f"{column}: {conflicts} conflicting order IDs")

# Check how many duplicate groups contain both sources
source_counts = duplicates.groupby("order_id")["source_system"].nunique()

print("\nDuplicate groups with both sources:")
print((source_counts > 1).sum())

print("\nDuplicate groups with only one source:")
print((source_counts == 1).sum())
