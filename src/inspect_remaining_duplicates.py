
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

duplicates = orders[
    orders.duplicated("order_id", keep=False)
].copy()

source_counts = duplicates.groupby("order_id")["source_system"].nunique()
single_source_ids = source_counts[source_counts == 1].index

single_source = duplicates[
    duplicates["order_id"].isin(single_source_ids)
]

# Find non-identical duplicate groups
for order_id, group in single_source.groupby("order_id"):
    if len(group.drop_duplicates()) > 1:
        print("\nOrder ID:", order_id)

        # Display only columns that differ
        different_columns = [
            col for col in group.columns
            if group[col].nunique(dropna=False) > 1
        ]

        print(group[different_columns].to_string(index=False))

        # Display only first 10 examples
        if order_id == list(
            single_source.groupby("order_id").groups.keys()
        )[9]:
            break
