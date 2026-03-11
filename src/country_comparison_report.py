from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "macro_indicators_clean.csv"
RESULTS_DIR = PROJECT_ROOT / "results"

RESULTS_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)

latest_year = df["year"].max()
latest_df = df[df["year"] == latest_year].copy()

latest_df = latest_df.rename(
    columns={
        "GDP growth (annual %)": "gdp_growth",
        "Inflation, consumer prices (annual %)": "inflation",
        "Unemployment, total (% of total labor force) (modeled ILO estimate)": "unemployment",
    }
)

latest_df["gdp_growth_rank"] = latest_df["gdp_growth"].rank(ascending=False, method="dense")
latest_df["inflation_rank"] = latest_df["inflation"].rank(ascending=False, method="dense")
latest_df["unemployment_rank"] = latest_df["unemployment"].rank(ascending=False, method="dense")

latest_df = latest_df.sort_values("country_name").reset_index(drop=True)

print(f"Country comparison for {latest_year}")
print(latest_df)

output_path = RESULTS_DIR / f"country_comparison_ranked_{latest_year}.csv"
latest_df.to_csv(output_path, index=False)

print("\nSaved ranked report to:")
print(output_path)