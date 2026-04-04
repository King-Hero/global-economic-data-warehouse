from __future__ import annotations

import pandas as pd


def prepare_series(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["year", "value"]).copy()
    df["year"] = df["year"].astype(int)
    df = (
        df.sort_values(["year", "source_priority"])
        .groupby("year", as_index=False)
        .head(1)
        .sort_values("year")
        .reset_index(drop=True)
    )
    return df[["year", "value"]].copy()


def split_train_test(df: pd.DataFrame, holdout_size: int = 3) -> tuple[pd.DataFrame, pd.DataFrame]:
    if len(df) <= holdout_size + 1:
        return df.copy(), df.iloc[0:0].copy()
    return df.iloc[:-holdout_size].copy(), df.iloc[-holdout_size:].copy()
