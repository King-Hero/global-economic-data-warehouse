from pathlib import Path
import pandas as pd

data_path = Path("data/raw")
files = list(data_path.glob("world_bank_macro_raw_*.csv"))

latest_file = sorted(files)[-1]
df = pd.read_csv(latest_file)

print("Latest file:", latest_file)
print("Shape:", df.shape)
print("\nColumns:")
print(df.columns.tolist())

print("\nCountries:")
print(df["country_name"].dropna().unique())

print("\nIndicators:")
print(df["indicator_name"].dropna().unique())

print("\nDate range:")
print(df["date"].min(), "to", df["date"].max())

print("\nMissing values:")
print(df.isna().sum())
