from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

FEATURE_PATH = PROJECT_ROOT / "data" / "features" / "country_macro_features.csv"
PROFILE_PATH = PROJECT_ROOT / "results" / "country_macro_profiles.csv"
REGIME_PATH = PROJECT_ROOT / "results" / "country_macro_regimes.csv"
MOMENTUM_PATH = PROJECT_ROOT / "results" / "macro_momentum_signals.csv"

OUTPUT_PATH = PROJECT_ROOT / "results" / "global_macro_snapshot.csv"


def main():

    features = pd.read_csv(FEATURE_PATH)
    profiles = pd.read_csv(PROFILE_PATH)
    regimes = pd.read_csv(REGIME_PATH)
    momentum = pd.read_csv(MOMENTUM_PATH)

    # Latest macro values
    latest_features = (
        features.sort_values("year")
        .groupby("country_name")
        .tail(1)
        .reset_index(drop=True)
    )

    macro_levels = latest_features[
        [
            "country_name",
            "year",
            "gdp_growth",
            "inflation",
            "unemployment",
        ]
    ]

    snapshot = macro_levels.merge(
        profiles[
            [
                "country_name",
                "growth_score",
                "labor_market_score",
                "inflation_pressure_score",
                "macro_opportunity_score",
                "macro_risk_score",
            ]
        ],
        on="country_name",
        how="left",
    )

    snapshot = snapshot.merge(
        regimes[["country_name", "macro_regime"]],
        on="country_name",
        how="left",
    )

    snapshot = snapshot.merge(
        momentum[["country_name", "macro_momentum_regime"]],
        on="country_name",
        how="left",
    )

    snapshot = snapshot.sort_values("macro_opportunity_score", ascending=False)

    snapshot.to_csv(OUTPUT_PATH, index=False)

    print("\nGlobal Macro Snapshot Created\n")
    print(snapshot)
    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
