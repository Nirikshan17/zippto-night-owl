
from pathlib import Path
import pandas as pd

# Find the project folder
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Dataset folder
DATA_DIR = PROJECT_DIR / "data" / "raw"

# List the CSV files
print("Checking Zippto dataset...\n")

for file in DATA_DIR.glob("*.csv"):
    df = pd.read_csv(file, nrows=5)

    print("=" * 50)
    print("File:", file.name)
    print("Columns:", list(df.columns))
    print("First 5 rows:")
    print(df.head())
    print()