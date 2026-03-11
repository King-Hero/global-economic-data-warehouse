from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "macro_indicators_clean.csv"
RESULTS_DIR = PROJECT_ROOT / "results"

RESULTS_DIR.mkdir(exist_ok=True)


def get_latest_valid_snapshot(df: pd.DataFrame, column_name: str) -> pd.DataFrame:
    valid_df = df.dropna(subset=[column_name]).copy()

    if valid_df.empty:
        raise ValueError(f"No valid data found for {column_name}")

    latest_year = int(valid_df["year"].max())

    snapshot = valid_df[valid_df["year"] == latest_year].copy()

    if snapshot.empty:
        raise ValueError(f"No snapshot rows found for {column_name} in year {latest_year}")

    snapshot["metric_year"] = latest_year
    return snapshot


def min_max_score(series: pd.Series, reverse: bool = False) -> pd.Series:
    min_val = series.min()
    max_val = series.max()

    if pd.isna(min_val) or pd.isna(max_val):
        return pd.Series([None] * len(series), index=series.index)

    if min_val == max_val:
        return pd.Series([5.0] * len(series), index=series.index)

    scaled = 1 + 9 * ((series - min_val) / (max_val - min_val))

    if reverse:
        scaled = 11 - scaled

    return scaled.round(2)


def main() -> None:
    df = pd.read_csv(DATA_PATH)

    df = df.rename(
        columns={
            "GDP growth (annual %)": "gdp_growth",
            "Inflation, consumer prices (annual %)": "inflation",
            "Unemployment, total (% of total labor force) (modeled ILO estimate)": "unemployment",
        }
    )

    gdp_snapshot = get_latest_valid_snapshot(df, "gdp_growth")[
        ["country_name", "year", "gdp_growth", "metric_year"]
    ].rename(columns={"year": "gdp_year"})

    inflation_snapshot = get_latest_valid_snapshot(df, "inflation")[
        ["country_name", "year", "inflation", "metric_year"]
    ].rename(columns={"year": "inflation_year"})

    labor_snapshot = get_latest_valid_snapshot(df, "unemployment")[
        ["country_name", "year", "unemployment", "metric_year"]
    ].rename(columns={"year": "labor_year"})

    profile_df = gdp_snapshot.merge(
        inflation_snapshot[["country_name", "inflation", "inflation_year"]],
        on="country_name",
        how="outer",
    ).merge(
        labor_snapshot[["country_name", "unemployment", "labor_year"]],
        on="country_name",
        how="outer",
    )

    profile_df["growth_score"] = min_max_score(profile_df["gdp_growth"], reverse=False)
    profile_df["inflation_pressure_score"] = min_max_score(profile_df["inflation"], reverse=False)
    profile_df["labor_market_score"] = min_max_score(profile_df["unemployment"], reverse=True)

    profile_df["overall_macro_score"] = (
        profile_df[["growth_score", "inflation_pressure_score", "labor_market_score"]]
        .mean(axis=1)
        .round(2)
    )

    profile_df = profile_df.sort_values("overall_macro_score", ascending=False).reset_index(drop=True)

    output_path = RESULTS_DIR / "country_macro_profiles.csv"
    profile_df.to_csv(output_path, index=False)

    print("Country macro profiles generated successfully.")
    print("\nPreview:")
    print(profile_df)
    print(f"\nSaved to: {output_path}")


if __name__ == "__main__":
    main()
