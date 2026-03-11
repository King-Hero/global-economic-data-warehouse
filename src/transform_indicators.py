from pathlib import Path
import pandas as pd

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def load_latest_raw():

    files = list(RAW_DIR.glob("world_bank_macro_raw_*.csv"))

    latest_file = sorted(files)[-1]

    print("Loading:", latest_file)

    return pd.read_csv(latest_file)


def clean_dataset(df):

    # Keep relevant columns
    df = df[
        [
            "country_name",
            "country_code",
            "indicator_name",
            "date",
            "value",
        ]
    ]

    # Convert date to numeric
    df["date"] = pd.to_numeric(df["date"], errors="coerce")

    # Rename columns
    df = df.rename(
        columns={
            "date": "year",
            "value": "indicator_value",
        }
    )

    # Remove missing indicator values
    df = df.dropna(subset=["indicator_value"])

    # Sort data
    df = df.sort_values(
        ["country_name", "indicator_name", "year"]
    )

    return df


def pivot_dataset(df):

    pivot = df.pivot_table(
        index=["country_name", "year"],
        columns="indicator_name",
        values="indicator_value",
    )

    pivot = pivot.reset_index()

    return pivot


def save_dataset(df):

    output = PROCESSED_DIR / "macro_indicators_clean.csv"

    df.to_csv(output, index=False)

    print("Saved cleaned dataset:", output)


def main():

    raw_df = load_latest_raw()

    clean_df = clean_dataset(raw_df)

    pivot_df = pivot_dataset(clean_df)

    save_dataset(pivot_df)

    print("Final dataset shape:", pivot_df.shape)


if __name__ == "__main__":
    main()
