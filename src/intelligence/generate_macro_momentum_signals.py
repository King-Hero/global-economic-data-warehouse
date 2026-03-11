from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = PROJECT_ROOT / "data" / "features" / "country_macro_features.csv"
OUTPUT_PATH = PROJECT_ROOT / "results" / "macro_momentum_signals.csv"


def classify_growth_signal(value):
    if pd.isna(value):
        return "No Data"
    if value > 0.5:
        return "Accelerating"
    if value < -0.5:
        return "Slowing"
    return "Stable"


def classify_inflation_signal(value):
    if pd.isna(value):
        return "No Data"
    if value > 0.5:
        return "Rising"
    if value < -0.5:
        return "Cooling"
    return "Stable"


def classify_labor_signal(value):
    if pd.isna(value):
        return "No Data"
    if value > 0.2:
        return "Improving"
    if value < -0.2:
        return "Weakening"
    return "Stable"


def classify_macro_momentum(row):

    growth = row["growth_signal"]
    inflation = row["inflation_signal"]
    labor = row["labor_signal"]

    if growth == "Accelerating" and inflation == "Cooling" and labor == "Improving":
        return "Strong Expansion"

    if growth == "Accelerating" and inflation == "Rising":
        return "Overheating Risk"

    if growth == "Slowing" and labor == "Weakening":
        return "Growth Deteriorating"

    if inflation == "Rising" and growth != "Accelerating":
        return "Inflation Risk"

    return "Mixed"


def main():

    df = pd.read_csv(INPUT_PATH)

    # Latest year per country
    latest_df = (
        df.sort_values("year")
        .groupby("country_name")
        .tail(1)
        .reset_index(drop=True)
    )

    latest_df["growth_signal"] = latest_df["growth_momentum"].apply(classify_growth_signal)

    latest_df["inflation_signal"] = latest_df["inflation_momentum"].apply(classify_inflation_signal)

    latest_df["labor_signal"] = latest_df["labor_momentum"].apply(classify_labor_signal)

    latest_df["macro_momentum_regime"] = latest_df.apply(classify_macro_momentum, axis=1)

    output_cols = [
        "country_name",
        "year",
        "growth_momentum",
        "inflation_momentum",
        "labor_momentum",
        "growth_signal",
        "inflation_signal",
        "labor_signal",
        "macro_momentum_regime",
    ]

    result_df = latest_df[output_cols].sort_values("country_name")

    result_df.to_csv(OUTPUT_PATH, index=False)

    print("\nMacro momentum signals generated.\n")

    print(result_df)

    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
