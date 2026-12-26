
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"

raw = pd.read_csv(RAW_DIR / "orders.csv")
clean = pd.read_csv(PROCESSED_DIR / "orders_cleaned.csv")

# Reproduce deduplication to count test orders accurately
raw["source_priority"] = raw["source_system"].map({
    "app": 0,
    "legacy_pos": 1
})

unique_raw = (
    raw.sort_values("source_priority")
    .drop_duplicates(subset="order_id", keep="first")
)

test_count = (
    unique_raw["is_test"].astype(str).str.lower() == "true"
).sum()

print("\n1. ROW COUNTS")
print("Raw rows:", len(raw))
print("Duplicate rows removed:", raw["order_id"].duplicated().sum())
print("Unique rows after deduplication:", len(unique_raw))
print("Test orders removed:", test_count)
print("Final cleaned rows:", len(clean))

print("\n2. TIMESTAMP QUALITY")
print("Raw UTC-source rows:",
      (raw["source_system"] == "legacy_pos").sum())
print("Raw app-source rows:",
      (raw["source_system"] == "app").sum())
print("Missing IST timestamps:", clean["created_at_ist"].isna().sum())

print("\n3. CITY STANDARDISATION")
print("\nRaw city names:")
print(raw["city"].value_counts().to_string())

print("\nCleaned city names:")
print(clean["city"].value_counts().to_string())

print("\n4. ORDER STATUS")
print(clean["status"].value_counts().to_string())

print("\n5. REFUND CHECK")
print("Refund rows:", (clean["status"] == "REFUNDED").sum())
print("Negative GMV rows:", (clean["gmv"] < 0).sum())

print("\n6. FINAL DATASET CHECK")
print("Night orders:", (clean["is_night"] == True).sum())
print("Day orders:", (clean["is_night"] == False).sum())
print("Missing values by column:")
print(clean.isna().sum().to_string())

print("\n7. MISSING VALUES BY ORDER STATUS")

print("\nMissing delivered_minutes by status:")
print(
    clean.groupby("status")["delivered_minutes"]
    .apply(lambda x: x.isna().sum())
    .to_string()
)

print("\nTotal rows by status:")
print(clean["status"].value_counts().to_string())

print("\nMissing promo_code by status:")
print(
    clean.groupby("status")["promo_code"]
    .apply(lambda x: x.isna().sum())
    .to_string()
)

print("\nDelivered orders with missing delivery time:")
print(
    clean[
        (clean["status"] == "DELIVERED") &
        (clean["delivered_minutes"].isna())
    ].shape[0]
)
