
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Load original data
orders = pd.read_csv(RAW_DIR / "orders.csv")

print("Original rows:", len(orders))

# Step 1: Standardise city names
city_mapping = {
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad"
}

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

print("Cities after standardisation:")
print(orders["city"].value_counts(dropna=False))

# Step 2: Prefer app records when both sources exist
orders["source_priority"] = orders["source_system"].map({
    "app": 0,
    "legacy_pos": 1
})

orders = orders.sort_values(
    ["order_id", "source_priority"]
)

orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
)

orders = orders.drop(columns=["source_priority"])

print("\nRows after deduplication:", len(orders))

# Step 3: Remove test orders
orders["is_test"] = (
    orders["is_test"]
    .astype(str)
    .str.lower()
    .map({"true": True, "false": False})
)

test_count = orders["is_test"].sum()

orders = orders[~orders["is_test"]].copy()

print("Test orders removed:", test_count)
print("Rows after test-order removal:", len(orders))

# Save cleaned data
output_file = PROCESSED_DIR / "orders_cleaned.csv"
orders.to_csv(output_file, index=False)

print("\nCleaned dataset saved to:", output_file)
print("Cleaning complete!")
