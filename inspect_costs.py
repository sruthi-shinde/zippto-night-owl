
import pandas as pd
import json
from pathlib import Path

folder = Path(__file__).parent

stores = pd.read_csv(folder / "stores.csv")
rider_cost = pd.read_csv(folder / "cost_rider_by_hour.csv")

with open(folder / "cost_sheet.json", "r") as f:
    cost_sheet = json.load(f)

print("========== STORE INFORMATION ==========")
print("Columns:", stores.columns.tolist())
print(stores.to_string(index=False))

print("\n========== NIGHT-ENABLED STORES ==========")
print(stores["night_enabled"].value_counts())

print("\n========== RIDER COSTS ==========")
print(rider_cost.to_string(index=False))

print("\n========== COST SHEET ==========")
print(cost_sheet)

print("\n========== INSPECTION COMPLETE ==========")
