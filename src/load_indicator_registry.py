from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = PROJECT_ROOT / "config" / "indicator_registry.csv"


def load_indicator_registry() -> pd.DataFrame:
    df = pd.read_csv(REGISTRY_PATH)

    required_columns = [
        "indicator_id",
        "source_system",
        "source_indicator_code",
        "indicator_name",
        "domain",
        "frequency",
        "unit",
        "description",
        "is_active",
    ]

    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Registry is missing required columns: {missing_columns}")

    return df


def main() -> None:
    df = load_indicator_registry()

    print("Indicator registry loaded successfully.")
    print("Shape:", df.shape)
    print("\nIndicators:")
    print(df[["indicator_id", "source_system", "indicator_name", "domain", "is_active"]])


if __name__ == "__main__":
    main()
