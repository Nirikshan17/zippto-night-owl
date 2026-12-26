
from pathlib import Path
import pandas as pd

# Locate project and dataset
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data" / "raw"

# Load orders
orders = pd.read_csv(DATA_DIR / "orders.csv")

print("\n========== ZIPTTO DATA QUALITY REPORT ==========\n")

# 1. Total rows and columns
print("1. DATASET SIZE")
print("Total rows:", len(orders))
print("Total columns:", len(orders.columns))

# 2. Duplicate order IDs
print("\n2. DUPLICATES")
print("Duplicate order IDs:",
      orders["order_id"].duplicated().sum())

# 3. Missing values
print("\n3. MISSING VALUES")
print(orders.isnull().sum())

# 4. City names
print("\n4. CITY NAMES")
print(orders["city"].value_counts(dropna=False))

# 5. Order statuses
print("\n5. ORDER STATUSES")
print(orders["status"].value_counts(dropna=False))

# 6. Test orders
print("\n6. TEST ORDERS")
print(orders["is_test"].value_counts(dropna=False))

# 7. Timestamp sources
print("\n7. TIMESTAMP SOURCES")
print(orders["source_system"].value_counts(dropna=False))

# 8. Negative values
print("\n8. NEGATIVE VALUES")
for col in ["gmv", "discount", "delivery_fee"]:
    print(col, ":", (orders[col] < 0).sum())

# 9. Date range
print("\n9. RAW TIMESTAMP RANGE")
print("Earliest:", orders["created_at"].min())
print("Latest:", orders["created_at"].max())