
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"

orders = pd.read_csv(RAW_DIR / "orders.csv")

refunds = orders[orders["status"] == "REFUNDED"]

print("========== REFUND SAMPLES ==========")

print(
    refunds[
        ["order_id", "customer_id", "store_id", "city",
         "created_at", "source_system", "status",
         "gmv", "discount", "delivery_fee"]
    ].head(15).to_string(index=False)
)

print("\n========== REFUND DATE RANGE ==========")
print("Earliest:", refunds["created_at"].min())
print("Latest:", refunds["created_at"].max())

print("\n========== REFUND CUSTOMER CHECK ==========")
print("Unique refund customers:", refunds["customer_id"].nunique())
print("Unique refund stores:", refunds["store_id"].nunique())