from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

FEATURE_PATH = PROJECT_ROOT / "data" / "features" / "country_macro_features.csv"
PROFILE_PATH = PROJECT_ROOT / "results" / "country_macro_profiles.csv"
REGIME_PATH = PROJECT_ROOT / "results" / "country_macro_regimes.csv"
MOMENTUM_PATH = PROJECT_ROOT / "results" / "macro_momentum_signals.csv"

OUTPUT_PATH = PROJECT_ROOT / "results" / "global_macro_snapshot.csv"


def get_latest_valid_metric(df: pd.DataFrame, value_col: str, year_col_name: str) -> pd.DataFrame:
    valid_df = df.dropna(subset=[value_col]).copy()

    latest_metric = (
        valid_df.sort_values("year")
        .groupby("country_name")
        .tail(1)
        .reset_index(drop=True)
    )

    return latest_metric[["country_name", "year", value_col]].rename(
        columns={"year": year_col_name}
    )


def main():
    features = pd.read_csv(FEATURE_PATH)
    profiles = pd.read_csv(PROFILE_PATH)
    regimes = pd.read_csv(REGIME_PATH)
    momentum = pd.read_csv(MOMENTUM_PATH)

    gdp_latest = get_latest_valid_metric(features, "gdp_growth", "gdp_year")
    inflation_latest = get_latest_valid_metric(features, "inflation", "inflation_year")
    labor_latest = get_latest_valid_metric(features, "unemployment", "labor_year")

    snapshot = gdp_latest.merge(
        inflation_latest,
        on="country_name",
        how="outer",
    ).merge(
        labor_latest,
        on="country_name",
        how="outer",
    )

    snapshot = snapshot.merge(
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

    snapshot = snapshot.sort_values("macro_opportunity_score", ascending=False).reset_index(drop=True)

    snapshot.to_csv(OUTPUT_PATH, index=False)

    print("\nGlobal Macro Snapshot Created\n")
    print(snapshot)
    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
