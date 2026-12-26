
from pathlib import Path
import pandas as pd
import json

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"

# Load cost files
with open(RAW_DIR / "cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")

print("========== COST SHEET ==========")
print(json.dumps(cost_sheet, indent=4))

print("\n========== RIDER COST BY HOUR ==========")
print(rider_cost.to_string(index=False))

print("\n========== STORE INFORMATION ==========")
print(stores.head(10).to_string(index=False))

print("\nTotal stores:", len(stores))
print("Night-enabled stores:", stores["night_enabled"].sum())

print("\nNight-enabled stores by city:")
print(
    stores[stores["night_enabled"] == True]
    .groupby("city")
    .size()
    .to_string()
)