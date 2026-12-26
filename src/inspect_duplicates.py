
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

# Select all rows whose order ID appears more than once
duplicates = orders[
    orders.duplicated("order_id", keep=False)
].copy()

# Sort them so matching order IDs appear together
duplicates = duplicates.sort_values("order_id")

print("Total rows involved:", len(duplicates))
print("Unique duplicate order IDs:", duplicates["order_id"].nunique())

# Display 10 duplicate order IDs for inspection
sample_ids = duplicates["order_id"].drop_duplicates().head(10)

print("\nSAMPLE DUPLICATE RECORDS:\n")

for order_id in sample_ids:
    print("\nOrder ID:", order_id)

    print(
        duplicates[duplicates["order_id"] == order_id][
            ["order_id", "city", "created_at",
             "source_system", "status", "gmv", "is_test"]
        ].to_string(index=False)
    )
