from pathlib import Path
import pandas as pd

# Paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "macro_indicators_clean.csv"
RESULTS_DIR = PROJECT_ROOT / "results"

RESULTS_DIR.mkdir(exist_ok=True)

# Load data
df = pd.read_csv(DATA_PATH)

# Rename long columns to simpler names
df = df.rename(
    columns={
        "GDP growth (annual %)": "gdp_growth",
        "Inflation, consumer prices (annual %)": "inflation",
        "Unemployment, total (% of total labor force) (modeled ILO estimate)": "unemployment",
    }
)


def get_latest_valid_year(dataframe, column_name):
    valid_df = dataframe.dropna(subset=[column_name])
    if valid_df.empty:
        return None
    return int(valid_df["year"].max())


def get_indicator_summary(dataframe, column_name, label):
    latest_year = get_latest_valid_year(dataframe, column_name)

    if latest_year is None:
        return [
            f"{label}: no data available."
        ]

    latest_df = dataframe[dataframe["year"] == latest_year].dropna(subset=[column_name]).copy()

    if latest_df.empty:
        return [
            f"{label}: no data available."
        ]

    highest_row = latest_df.loc[latest_df[column_name].idxmax()]
    lowest_row = latest_df.loc[latest_df[column_name].idxmin()]

    lines = [
        f"{label} ({latest_year})",
        f"Highest: {highest_row['country_name']} at {highest_row[column_name]:.2f}%",
        f"Lowest: {lowest_row['country_name']} at {lowest_row[column_name]:.2f}%",
    ]

    return lines


report_lines = ["Economic Intelligence Report", ""]

report_lines.extend(get_indicator_summary(df, "gdp_growth", "GDP Growth"))
report_lines.append("")

report_lines.extend(get_indicator_summary(df, "inflation", "Inflation"))
report_lines.append("")

report_lines.extend(get_indicator_summary(df, "unemployment", "Unemployment"))
report_lines.append("")

report = "\n".join(report_lines)

print(report)

output_path = RESULTS_DIR / "economic_insights_latest_by_indicator.txt"
with open(output_path, "w", encoding="utf-8") as file:
    file.write(report)

print("\nSaved report to:")
print(output_path)
