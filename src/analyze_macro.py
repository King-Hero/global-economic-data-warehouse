from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "macro_indicators_clean.csv"
RESULTS_DIR = PROJECT_ROOT / "results"

RESULTS_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)

print("Dataset shape:", df.shape)

countries = df["country_name"].unique()

indicators = [
    "GDP growth (annual %)",
    "Inflation, consumer prices (annual %)",
    "Unemployment, total (% of total labor force) (modeled ILO estimate)"
]

for indicator in indicators:

    plt.figure(figsize=(10,5))

    for country in countries:

        subset = df[df["country_name"] == country]

        plt.plot(subset["year"], subset[indicator], label=country)

    plt.title(indicator)
    plt.xlabel("Year")
    plt.ylabel("Value")
    plt.legend()

    filename = indicator.replace(" ", "_").replace("%","").replace("(","").replace(")","")
    plt.savefig(RESULTS_DIR / f"{filename}.png")

    plt.close()

print("Charts saved to results folder.")
