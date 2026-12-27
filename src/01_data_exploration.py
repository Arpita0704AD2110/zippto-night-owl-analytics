import pandas as pd
import json
from pathlib import Path

# Dataset folder
DATA_PATH = Path("data/raw")

# Load datasets
orders = pd.read_csv(DATA_PATH / "orders.csv")
customers = pd.read_csv(DATA_PATH / "customers.csv")
stores = pd.read_csv(DATA_PATH / "stores.csv")
riders = pd.read_csv(DATA_PATH / "riders.csv")
experiment = pd.read_csv(
    DATA_PATH / "experiment_assignment.csv"
)
rider_cost = pd.read_csv(
    DATA_PATH / "cost_rider_by_hour.csv"
)

with open(DATA_PATH / "cost_sheet.json") as file:
    cost_sheet = json.load(file)

# Dataset dimensions
print("\n===== DATASET OVERVIEW =====")

print("Orders:", orders.shape)
print("Customers:", customers.shape)
print("Stores:", stores.shape)
print("Riders:", riders.shape)
print("Experiment:", experiment.shape)
print("Rider costs:", rider_cost.shape)

# Orders exploration
print("\n===== FIRST FIVE ORDERS =====")
print(orders.head())

print("\n===== COLUMN NAMES =====")
print(orders.columns.tolist())

print("\n===== DATA TYPES =====")
print(orders.dtypes)

print("\n===== MISSING VALUES =====")
print(orders.isnull().sum())

print("\n===== ORDER STATUS =====")
print(orders["status"].value_counts())

print("\n===== DUPLICATE RECORDS =====")
print("Exact duplicates:", orders.duplicated().sum())

print(
    "Duplicate order IDs:",
    orders.duplicated("order_id").sum()
)

print("\n===== CITY NAMES =====")
print(orders["city"].value_counts())

print("\n===== SOURCE SYSTEMS =====")
print(orders["source_system"].value_counts())

print("\n===== COST SHEET =====")
print(cost_sheet)