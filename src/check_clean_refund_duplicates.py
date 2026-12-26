
import pandas as pd

# Load cleaned data
df = pd.read_csv("data/processed/orders_cleaned.csv")

refunds = df[df["status"] == "REFUNDED"].copy()
delivered = df[df["status"] == "DELIVERED"].copy()

# Remove -R suffix from refund IDs
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

print("========== CLEANED REFUND VALIDATION ==========")

print("Refund rows:", len(refunds))
print("Unique refund IDs:", refunds["order_id"].nunique())

print("Delivered rows:", len(delivered))
print("Unique delivered order IDs:", delivered["order_id"].nunique())

print(
    "Duplicate delivered IDs:",
    delivered["order_id"].duplicated().sum()
)

print(
    "Duplicate refund IDs:",
    refunds["order_id"].duplicated().sum()
)

# Match refunds to delivered orders
merged = refunds.merge(
    delivered[["order_id", "customer_id", "store_id"]],
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original"),
    indicator=True
)

print("\nMatched refund rows:", (merged["_merge"] == "both").sum())
print("Unmatched refund rows:", (merged["_merge"] == "left_only").sum())

print(
    "Unique original orders refunded:",
    merged.loc[merged["_merge"] == "both", "original_order_id"].nunique()
)

print("\nRefund rows with duplicate original matches:")
print(
    merged[merged.duplicated("order_id_original", keep=False)][
        ["order_id_refund", "order_id_original"]
    ].head(10)
)