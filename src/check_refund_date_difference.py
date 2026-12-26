
import pandas as pd

orders = pd.read_csv("data/processed/orders_cleaned.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)

launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

delivered = orders[orders["status"] == "DELIVERED"].copy()
refunds = orders[orders["status"] == "REFUNDED"].copy()

refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

# Find original delivered order dates
originals = delivered[
    ["order_id", "created_at_ist"]
].rename(columns={
    "order_id": "original_order_id",
    "created_at_ist": "original_order_date"
})

refunds = refunds.merge(
    originals,
    on="original_order_id",
    how="left",
    validate="one_to_one"
)

# Refund transaction date since launch
refunds_since_launch = refunds[
    refunds["created_at_ist"] >= launch_date
]

# Original order date since launch
original_orders_since_launch = refunds[
    refunds["original_order_date"] >= launch_date
]

# Refund issued since launch, but original order before launch
difference = refunds[
    (refunds["created_at_ist"] >= launch_date) &
    (refunds["original_order_date"] < launch_date)
]

print("Refunds issued since launch:", len(refunds_since_launch))
print("Refunds for orders placed since launch:", len(original_orders_since_launch))
print("Refunds issued since launch for older orders:", len(difference))

print("\nSample of the 33 records:")
print(
    difference[
        ["order_id", "original_order_id",
         "created_at_ist", "original_order_date", "gmv"]
    ].head(10).to_string(index=False)
)