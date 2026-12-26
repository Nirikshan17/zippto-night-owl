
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

non_identical = []

for order_id, group in single_source.groupby("order_id"):
    if len(group.drop_duplicates()) > 1:
        different_columns = [
            col for col in group.columns
            if group[col].nunique(dropna=False) > 1
        ]

        non_identical.append((order_id, different_columns))

# Count the columns causing differences
column_counts = {}

for order_id, columns in non_identical:
    for column in columns:
        column_counts[column] = column_counts.get(column, 0) + 1

print("Non-identical duplicate groups:", len(non_identical))
print("\nColumns causing differences:")

for column, count in column_counts.items():
    print(column, ":", count)

print("\nGroups with differences beyond city:",
      sum(any(col != "city" for col in cols)
          for _, cols in non_identical))
