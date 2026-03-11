from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SNAPSHOT_PATH = PROJECT_ROOT / "results" / "global_macro_snapshot.csv"
RANKINGS_PATH = PROJECT_ROOT / "results" / "global_macro_rankings.csv"
MOMENTUM_PATH = PROJECT_ROOT / "results" / "macro_momentum_signals.csv"
COUNTRY_REGISTRY_PATH = PROJECT_ROOT / "config" / "country_registry.csv"

OUTPUT_DIR = PROJECT_ROOT / "data" / "presentation"
OUTPUT_PATH = OUTPUT_DIR / "page_1_executive_overview.csv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_is_active(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.upper()
        .isin(["TRUE", "1", "YES", "Y"])
    )


def main() -> None:
    snapshot = pd.read_csv(SNAPSHOT_PATH)
    rankings = pd.read_csv(RANKINGS_PATH)
    momentum = pd.read_csv(MOMENTUM_PATH)
    countries = pd.read_csv(COUNTRY_REGISTRY_PATH)

    countries["is_active"] = normalize_is_active(countries["is_active"])
    countries = countries[countries["is_active"]].copy()

    country_cols = [
        "country_code",
        "country_name",
        "region",
        "income_group",
    ]
    countries = countries[country_cols]

    ranking_cols = [
        "country_name",
        "opportunity_rank",
        "low_risk_rank",
        "growth_rank",
        "labor_rank",
        "inflation_pressure_rank",
    ]
    rankings = rankings[ranking_cols]

    momentum_cols = [
        "country_name",
        "growth_signal",
        "inflation_signal",
        "labor_signal",
        "macro_momentum_regime",
    ]
    momentum = momentum[momentum_cols]

    page_df = snapshot.merge(
        rankings,
        on="country_name",
        how="left",
    )

    page_df = page_df.merge(
        momentum,
        on="country_name",
        how="left",
        suffixes=("", "_momentum"),
    )

    page_df = page_df.merge(
        countries,
        on="country_name",
        how="left",
    )

    # Prefer snapshot momentum regime if already present; otherwise fill from momentum file
    if "macro_momentum_regime_momentum" in page_df.columns:
        page_df["macro_momentum_regime"] = page_df["macro_momentum_regime"].fillna(
            page_df["macro_momentum_regime_momentum"]
        )
        page_df = page_df.drop(columns=["macro_momentum_regime_momentum"])

    # Helper flags for dashboard highlighting
    page_df["is_top_opportunity"] = page_df["opportunity_rank"] == 1
    page_df["is_lowest_risk"] = page_df["low_risk_rank"] == 1
    page_df["is_strongest_labor"] = page_df["labor_rank"] == 1
    page_df["is_highest_inflation_pressure"] = page_df["inflation_pressure_rank"] == 1

    # Countries to watch:
    # - top opportunity with reasonably low risk
    # - or explicit momentum concern regimes
    watch_regimes = ["Overheating Risk", "Growth Deteriorating", "Inflation Risk"]

    page_df["country_watch_flag"] = (
        (
            (page_df["opportunity_rank"] <= 2)
            & (page_df["low_risk_rank"] <= 3)
        )
        | (page_df["macro_momentum_regime"].isin(watch_regimes))
        | (page_df["inflation_pressure_rank"] <= 2)
    )

    final_cols = [
        "country_code",
        "country_name",
        "region",
        "income_group",
        "gdp_year",
        "gdp_growth",
        "inflation_year",
        "inflation",
        "labor_year",
        "unemployment",
        "growth_score",
        "labor_market_score",
        "inflation_pressure_score",
        "macro_opportunity_score",
        "macro_risk_score",
        "opportunity_rank",
        "low_risk_rank",
        "growth_rank",
        "labor_rank",
        "inflation_pressure_rank",
        "macro_regime",
        "macro_momentum_regime",
        "growth_signal",
        "inflation_signal",
        "labor_signal",
        "is_top_opportunity",
        "is_lowest_risk",
        "is_strongest_labor",
        "is_highest_inflation_pressure",
        "country_watch_flag",
    ]

    missing_final_cols = [col for col in final_cols if col not in page_df.columns]
    if missing_final_cols:
        raise ValueError(
            f"Page 1 dataset is missing required columns: {missing_final_cols}"
        )

    page_df = page_df[final_cols].copy()

    page_df = page_df.sort_values(
        ["opportunity_rank", "low_risk_rank", "country_name"],
        ascending=[True, True, True],
    ).reset_index(drop=True)

    page_df.to_csv(OUTPUT_PATH, index=False)

    print("\nPage 1 Executive Overview dataset created successfully.\n")
    print("Shape:", page_df.shape)
    print("\nColumns:")
    print(page_df.columns.tolist())
    print("\nPreview:")
    print(page_df)
    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
