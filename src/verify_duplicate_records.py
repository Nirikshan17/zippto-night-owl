
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

duplicates = orders[
    orders.duplicated("order_id", keep=False)
].copy()

# Identify duplicate groups containing only one source
source_counts = duplicates.groupby("order_id")["source_system"].nunique()
single_source_ids = source_counts[source_counts == 1].index

single_source = duplicates[
    duplicates["order_id"].isin(single_source_ids)
]

# Check whether all rows within each group are identical
exact_duplicate_groups = 0
non_identical_groups = 0

for order_id, group in single_source.groupby("order_id"):
    if len(group.drop_duplicates()) == 1:
        exact_duplicate_groups += 1
    else:
        non_identical_groups += 1

print("Single-source duplicate groups:", len(single_source_ids))
print("Exact duplicate groups:", exact_duplicate_groups)
print("Non-identical duplicate groups:", non_identical_groups)
