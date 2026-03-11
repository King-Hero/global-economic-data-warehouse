from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = PROJECT_ROOT / "config" / "country_registry.csv"


def load_country_registry() -> pd.DataFrame:
    df = pd.read_csv(REGISTRY_PATH)

    required_columns = [
        "country_code",
        "country_name",
        "region",
        "income_group",
        "is_active",
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Country registry is missing required columns: {missing_columns}")

    return df


def main() -> None:
    df = load_country_registry()

    print("Country registry loaded successfully.")
    print("Shape:", df.shape)
    print("\nCountries:")
    print(df[["country_code", "country_name", "region", "income_group", "is_active"]])


if __name__ == "__main__":
    main()
