from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "macro_indicators_clean.csv"
OUTPUT_DIR = PROJECT_ROOT / "data" / "features"
OUTPUT_PATH = OUTPUT_DIR / "country_macro_features.csv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def add_group_features(
    df: pd.DataFrame,
    value_col: str,
    prefix: str,
    higher_is_better: bool = True,
) -> pd.DataFrame:
    """
    Build feature columns for one metric:
    - level
    - year-over-year momentum
    - 3-year rolling average
    - 3-year rolling std dev
    - percentile rank by year
    """
    df = df.sort_values(["country_name", "year"]).copy()

    # Current level
    df[f"{prefix}_level"] = df[value_col]

    # Year-over-year change
    df[f"{prefix}_momentum"] = (
        df.groupby("country_name")[value_col].diff()
    )

    # 3-year rolling average
    df[f"{prefix}_3yr_avg"] = (
        df.groupby("country_name")[value_col]
        .transform(lambda s: s.rolling(window=3, min_periods=2).mean())
    )

    # 3-year rolling volatility
    df[f"{prefix}_3yr_volatility"] = (
        df.groupby("country_name")[value_col]
        .transform(lambda s: s.rolling(window=3, min_periods=2).std())
    )

    # Percentile rank within each year
    if higher_is_better:
        df[f"{prefix}_year_rank_pct"] = (
            df.groupby("year")[value_col]
            .rank(pct=True, ascending=True)
            .round(4)
        )
    else:
        # Lower values are better, so reverse the ranking logic
        df[f"{prefix}_year_rank_pct"] = (
            df.groupby("year")[value_col]
            .rank(pct=True, ascending=False)
            .round(4)
        )

    return df


def main() -> None:
    df = pd.read_csv(INPUT_PATH)

    df = df.rename(
        columns={
            "GDP growth (annual %)": "gdp_growth",
            "Inflation, consumer prices (annual %)": "inflation",
            "Unemployment, total (% of total labor force) (modeled ILO estimate)": "unemployment",
        }
    )

    required_columns = [
        "country_name",
        "year",
        "gdp_growth",
        "inflation",
        "unemployment",
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    df = df.sort_values(["country_name", "year"]).reset_index(drop=True)

    # Growth features
    df = add_group_features(
        df=df,
        value_col="gdp_growth",
        prefix="growth",
        higher_is_better=True,
    )

    # Inflation features
    df = add_group_features(
        df=df,
        value_col="inflation",
        prefix="inflation",
        higher_is_better=False,  # lower inflation is generally better from a stability view
    )

    # Labor features
    df = add_group_features(
        df=df,
        value_col="unemployment",
        prefix="labor",
        higher_is_better=False,  # lower unemployment is generally better
    )

    # Labor momentum should be positive when unemployment improves
    df["labor_momentum"] = (
        df.groupby("country_name")["unemployment"].diff() * -1
    )

    # Optional interpretation helpers
    df["growth_accelerating_flag"] = df["growth_momentum"] > 0
    df["inflation_accelerating_flag"] = df["inflation_momentum"] > 0
    df["labor_improving_flag"] = df["labor_momentum"] > 0

    feature_columns = [
        "country_name",
        "year",
        "gdp_growth",
        "inflation",
        "unemployment",
        "growth_level",
        "growth_momentum",
        "growth_3yr_avg",
        "growth_3yr_volatility",
        "growth_year_rank_pct",
        "inflation_level",
        "inflation_momentum",
        "inflation_3yr_avg",
        "inflation_3yr_volatility",
        "inflation_year_rank_pct",
        "labor_level",
        "labor_momentum",
        "labor_3yr_avg",
        "labor_3yr_volatility",
        "labor_year_rank_pct",
        "growth_accelerating_flag",
        "inflation_accelerating_flag",
        "labor_improving_flag",
    ]

    feature_df = df[feature_columns].copy()

    feature_df.to_csv(OUTPUT_PATH, index=False)

    print("Macro feature table created successfully.")
    print("\nShape:", feature_df.shape)
    print("\nColumns:")
    print(feature_df.columns.tolist())
    print("\nPreview:")
    print(feature_df.tail(10))
    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
