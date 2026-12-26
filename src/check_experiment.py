
import pandas as pd

# Load datasets
assignment = pd.read_csv("data/raw/experiment_assignment.csv")
customers = pd.read_csv("data/raw/customers.csv")
orders = pd.read_csv("data/processed/orders_cleaned.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)

launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

print("=" * 55)
print("EXPERIMENT RANDOMISATION VALIDATION")
print("=" * 55)

# 1. Assignment group sizes
print("\n1. ASSIGNED USERS BY GROUP")
print(assignment["experiment_group"].value_counts())

print("\nGroup percentages:")
print(
    (assignment["experiment_group"].value_counts(normalize=True) * 100)
    .round(2)
)

# 2. Check duplicate and missing assignments
print("\n2. ASSIGNMENT QUALITY")
print("Total assignment rows:", len(assignment))
print("Unique assigned customers:", assignment["customer_id"].nunique())
print("Duplicate assignments:", assignment["customer_id"].duplicated().sum())
print("Missing customer IDs:", assignment["customer_id"].isna().sum())
print("Missing experiment groups:", assignment["experiment_group"].isna().sum())

# 3. Check customer city balance
assignment_city = assignment.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left"
)

print("\n3. ASSIGNED USERS BY CITY AND GROUP")
print(
    pd.crosstab(
        assignment_city["city"],
        assignment_city["experiment_group"]
    )
)

print("\nCity percentages within each group:")
print(
    pd.crosstab(
        assignment_city["city"],
        assignment_city["experiment_group"],
        normalize="columns"
    ).mul(100).round(2)
)

# 4. Check assignment dates
print("\n4. ASSIGNMENT DATES")
print(assignment["assigned_at"].value_counts().head(10))

# 5. Prepare delivered night orders since launch
delivered = orders[
    (orders["status"] == "DELIVERED") &
    (orders["created_at_ist"] >= launch_date)
].copy()

delivered["hour"] = delivered["created_at_ist"].dt.hour

night_orders = delivered[
    delivered["hour"].between(0, 3)
].copy()

# 6. Count night orders per assigned customer
night_counts = night_orders.groupby("customer_id").size()

experiment = assignment.copy()

experiment["night_orders"] = (
    experiment["customer_id"].map(night_counts).fillna(0).astype(int)
)

print("\n5. NIGHT ORDERS PER ASSIGNED USER")
print(
    experiment.groupby("experiment_group").agg(
        assigned_users=("customer_id", "nunique"),
        users_with_night_orders=("night_orders", lambda x: (x > 0).sum()),
        total_night_orders=("night_orders", "sum"),
        avg_night_orders_per_user=("night_orders", "mean")
    ).round(3)
)

# 7. Calculate treatment lift
summary = experiment.groupby("experiment_group")["night_orders"].mean()

control = summary.get("control", 0)
treatment = summary.get("free_delivery", 0)

lift = (
    ((treatment - control) / control) * 100
    if control != 0 else None
)

print("\n6. QUESTION 12 RESULT")
print("Control night orders per assigned user:", round(control, 4))
print("Free delivery night orders per assigned user:", round(treatment, 4))
print("Percentage lift:", round(lift, 2) if lift is not None else "Undefined")
