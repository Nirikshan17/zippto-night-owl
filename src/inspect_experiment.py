
import pandas as pd

assignment = pd.read_csv("data/raw/experiment_assignment.csv")

print("========== EXPERIMENT DATA ==========")

print("\nColumns:")
print(assignment.columns.tolist())

print("\nTotal assignment rows:", len(assignment))
print("Unique assigned customers:", assignment["customer_id"].nunique())

print("\nExperiment groups:")
print(assignment["experiment_group"].value_counts(dropna=False))

print("\nDuplicate customer assignments:")
print(assignment["customer_id"].duplicated().sum())

print("\nMissing values:")
print(assignment.isnull().sum())

print("\nAssignment date range:")
print(assignment["assigned_at"].min())
print(assignment["assigned_at"].max())

print("\nSample records:")
print(assignment.head(10).to_string(index=False))