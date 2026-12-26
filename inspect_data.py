
from pathlib import Path
import pandas as pd
import json

# Project folder
DATA_DIR = Path(__file__).parent

print("=" * 60)
print("ZIPPT0 NIGHT OWL - DATASET INSPECTION")
print("=" * 60)

# Inspect all CSV files
for file in sorted(DATA_DIR.glob("*.csv")):
    print(f"\n\nFILE: {file.name}")

    try:
        df = pd.read_csv(file)

        print("Rows:", len(df))
        print("Columns:", len(df.columns))
        print("\nColumn names:")
        print(df.columns.tolist())

        print("\nData types:")
        print(df.dtypes)

        print("\nFirst 5 rows:")
        print(df.head().to_string(index=False))

    except Exception as error:
        print("Error reading file:", error)

# Inspect JSON cost sheet
json_file = DATA_DIR / "cost_sheet.json"

if json_file.exists():
    print("\n\nCOST SHEET:")
    with open(json_file, "r", encoding="utf-8") as f:
        cost_data = json.load(f)
    print(json.dumps(cost_data, indent=4))

print("\n\nDATASET INSPECTION COMPLETED!")
