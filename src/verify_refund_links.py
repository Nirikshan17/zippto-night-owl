
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(RAW_DIR / "orders.csv")

refunds = orders[orders["status"] == "REFUNDED"].copy()
originals = orders[orders["status"] == "DELIVERED"].copy()

# Remove the -R suffix from refund IDs
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

# Match refunds to their original delivered orders
matched = refunds.merge(
    originals,
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original"),
    indicator=True
)

print("========== REFUND LINK VALIDATION ==========")

print("Refund rows:", len(refunds))
print("Refund IDs matched to delivered orders:",
      (matched["_merge"] == "both").sum())
print("Refund IDs not matched:",
      (matched["_merge"] == "left_only").sum())

matched_rows = matched[matched["_merge"] == "both"]

print("\nCustomer ID mismatches:",
      (matched_rows["customer_id_refund"] !=
       matched_rows["customer_id_original"]).sum())

print("Store ID mismatches:",
      (matched_rows["store_id_refund"] !=
       matched_rows["store_id_original"]).sum())

print("\nSample refund links:")
print(
    matched_rows[
        ["order_id_refund", "order_id_original",
         "customer_id_refund", "customer_id_original",
         "created_at_refund", "created_at_original",
         "gmv_refund", "status_original"]
    ].head(10).to_string(index=False)
)