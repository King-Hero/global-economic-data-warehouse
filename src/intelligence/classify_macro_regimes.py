from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = PROJECT_ROOT / "results" / "country_macro_profiles.csv"
OUTPUT_PATH = PROJECT_ROOT / "results" / "country_macro_regimes.csv"


def classify_regime(row):
    growth = row["growth_score"]
    labor = row["labor_market_score"]
    inflation = row["inflation_pressure_score"]

    if growth >= 6 and labor >= 6 and inflation <= 4:
        return "Expansion"

    if growth >= 6 and labor >= 6 and inflation > 4:
        return "Overheating"

    if growth <= 4 and inflation >= 6:
        return "Fragile"

    if growth <= 4 or labor <= 4:
        return "Slowdown"

    return "Stable"


def main():
    df = pd.read_csv(INPUT_PATH)

    # Create composite scores if they do not already exist
    if "macro_opportunity_score" not in df.columns:
        df["macro_opportunity_score"] = (
            df[["growth_score", "labor_market_score"]]
            .mean(axis=1)
            .round(2)
        )

    if "macro_risk_score" not in df.columns:
        df["macro_risk_score"] = (
            df[["inflation_pressure_score"]]
            .mean(axis=1)
            .round(2)
        )

    df["macro_regime"] = df.apply(classify_regime, axis=1)

    df = df.sort_values("macro_opportunity_score", ascending=False).reset_index(drop=True)

    df.to_csv(OUTPUT_PATH, index=False)

    print("\nMacro regime classification complete.\n")
    print(
        df[
            [
                "country_name",
                "growth_score",
                "labor_market_score",
                "inflation_pressure_score",
                "macro_opportunity_score",
                "macro_risk_score",
                "macro_regime",
            ]
        ]
    )

    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
