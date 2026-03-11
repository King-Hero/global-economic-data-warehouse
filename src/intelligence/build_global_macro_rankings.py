from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = PROJECT_ROOT / "results" / "global_macro_snapshot.csv"
OUTPUT_PATH = PROJECT_ROOT / "results" / "global_macro_rankings.csv"


def add_rankings(df: pd.DataFrame) -> pd.DataFrame:
    ranked = df.copy()

    ranked["opportunity_rank"] = ranked["macro_opportunity_score"].rank(
        ascending=False, method="dense"
    )

    ranked["low_risk_rank"] = ranked["macro_risk_score"].rank(
        ascending=True, method="dense"
    )

    ranked["growth_rank"] = ranked["growth_score"].rank(
        ascending=False, method="dense"
    )

    ranked["labor_rank"] = ranked["labor_market_score"].rank(
        ascending=False, method="dense"
    )

    ranked["inflation_pressure_rank"] = ranked["inflation_pressure_score"].rank(
        ascending=False, method="dense"
    )

    return ranked


def print_rankings(df: pd.DataFrame) -> None:
    print("\nTop Opportunity Countries")
    print(
        df.sort_values("opportunity_rank")[
            ["country_name", "macro_opportunity_score", "opportunity_rank"]
        ]
    )

    print("\nLowest Risk Countries")
    print(
        df.sort_values("low_risk_rank")[
            ["country_name", "macro_risk_score", "low_risk_rank"]
        ]
    )

    print("\nStrongest Labor Markets")
    print(
        df.sort_values("labor_rank")[
            ["country_name", "labor_market_score", "labor_rank"]
        ]
    )

    print("\nHighest Inflation Pressure")
    print(
        df.sort_values("inflation_pressure_rank")[
            ["country_name", "inflation_pressure_score", "inflation_pressure_rank"]
        ]
    )

    print("\nBest Growth Scores")
    print(
        df.sort_values("growth_rank")[
            ["country_name", "growth_score", "growth_rank"]
        ]
    )


def main() -> None:
    df = pd.read_csv(INPUT_PATH)

    required_columns = [
        "country_name",
        "growth_score",
        "labor_market_score",
        "inflation_pressure_score",
        "macro_opportunity_score",
        "macro_risk_score",
    ]

    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Snapshot is missing required columns: {missing}")

    ranked_df = add_rankings(df)

    ranked_df = ranked_df.sort_values(
        ["opportunity_rank", "low_risk_rank"], ascending=[True, True]
    ).reset_index(drop=True)

    ranked_df.to_csv(OUTPUT_PATH, index=False)

    print("\nGlobal Macro Rankings Created")
    print(f"\nSaved to: {OUTPUT_PATH}")

    print_rankings(ranked_df)


if __name__ == "__main__":
    main()
