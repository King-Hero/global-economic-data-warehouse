from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

APP_FILE = Path(__file__).resolve()
FRONTEND_ROOT = APP_FILE.parents[1]
REPO_ROOT = APP_FILE.parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"

# Load the most likely env files explicitly so the app works whether it is
# launched from repo root, frontend/, or backend/.
for env_path in (REPO_ROOT / ".env", BACKEND_ROOT / ".env", FRONTEND_ROOT / ".env"):
    if env_path.exists():
        load_dotenv(env_path, override=False)

st.set_page_config(
    page_title="GEDW | Market Opportunity Scanner",
    page_icon="🌍",
    layout="wide",
)


# =========================
# DISPLAY LABELS
# =========================
DISPLAY_NAME_MAP = {
    "GDP Growth Annual": "GDP Growth",
    "Inflation CPI Annual": "Inflation",
    "Unemployment Rate": "Unemployment",
    "GDP Per Capita USD": "GDP Per Capita",
    "Current Account Percent of GDP": "Current Account",
    "Gross Public Debt Percent of GDP": "Public Debt",
    "Fiscal Balance Percent of GDP": "Fiscal Balance",
    "Trade Percent of GDP": "Trade",
    "FDI Inflows Percent of GDP": "FDI Inflows",
    "Policy Interest Rate": "Policy Rate",
    "US CPI Index": "US CPI",
    "US Treasury 10Y Yield": "US 10Y Yield",
    "US GDP Nominal Quarterly": "US GDP",
    "US M2 Money Supply": "US M2",
    "Yield Spread 10Y Minus 2Y": "Yield Spread 10Y–2Y",
}


def pretty_name(name: str) -> str:
    return DISPLAY_NAME_MAP.get(name, name)


# =========================
# CONNECTION
# =========================
def _clean_env(name: str) -> str | None:
    value = os.getenv(name)
    if value is None:
        return None

    cleaned = value.strip()
    if not cleaned or cleaned.lower() in {"none", "null"}:
        return None
    return cleaned


def _get_db_settings() -> dict[str, str]:
    settings = {
        "POSTGRES_HOST": _clean_env("POSTGRES_HOST"),
        "POSTGRES_PORT": _clean_env("POSTGRES_PORT"),
        "POSTGRES_DB": _clean_env("POSTGRES_DB"),
        "POSTGRES_USER": _clean_env("POSTGRES_USER"),
        "POSTGRES_PASSWORD": _clean_env("POSTGRES_PASSWORD"),
    }

    missing = [key for key, value in settings.items() if value is None]
    if missing:
        missing_list = ", ".join(missing)
        raise RuntimeError(
            "Missing database configuration: "
            f"{missing_list}. Set them in a .env file at repo root or backend/.env."
        )

    try:
        int(settings["POSTGRES_PORT"])
    except ValueError as exc:
        raise RuntimeError(
            "POSTGRES_PORT must be a valid integer in your .env configuration."
        ) from exc

    return settings


def get_engine():
    settings = _get_db_settings()
    db_url = (
        f"postgresql://{settings['POSTGRES_USER']}:{settings['POSTGRES_PASSWORD']}"
        f"@{settings['POSTGRES_HOST']}:{settings['POSTGRES_PORT']}"
        f"/{settings['POSTGRES_DB']}"
    )
    return create_engine(db_url, pool_pre_ping=True)


@st.cache_resource
def get_cached_engine():
    return get_engine()


def run_query(query: str, params: dict | None = None) -> pd.DataFrame:
    engine = get_cached_engine()
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn, params=params or {})


# =========================
# LOADERS
# =========================
@st.cache_data(ttl=3600)
def load_latest_snapshot() -> pd.DataFrame:
    return run_query("SELECT * FROM marts.mart_latest_by_country")


@st.cache_data(ttl=3600)
def load_annual_snapshot() -> pd.DataFrame:
    return run_query("SELECT * FROM marts.mart_annual_snapshot")


@st.cache_data(ttl=3600)
def load_discrepancy() -> pd.DataFrame:
    return run_query(
        """
        SELECT *
        FROM marts.mart_source_discrepancy
        ORDER BY absolute_difference DESC
        """
    )


@st.cache_data(ttl=3600)
def load_fred_monthly() -> pd.DataFrame:
    return run_query("SELECT * FROM marts.mart_fred_monthly")


@st.cache_data(ttl=3600)
def load_audit() -> pd.DataFrame:
    return run_query(
        """
        SELECT
            a.run_ts,
            s.source_name,
            a.pipeline_stage,
            a.rows_fetched,
            a.rows_staged,
            a.rows_loaded,
            a.rows_rejected,
            a.rows_revised,
            a.status,
            a.duration_seconds
        FROM warehouse.fact_ingestion_audit a
        LEFT JOIN warehouse.dim_source s
          ON a.source_key = s.source_key
        ORDER BY a.run_ts DESC
        """
    )


# =========================
# HELPERS
# =========================
def fmt_num(x) -> str:
    if pd.isna(x):
        return "—"
    x = float(x)
    if abs(x) >= 1000:
        return f"{x:,.1f}"
    return f"{x:.2f}"


def safe_series(df: pd.DataFrame, col: str) -> list:
    return sorted(df[col].dropna().unique().tolist())


def latest_per_country_indicator(df: pd.DataFrame) -> pd.DataFrame:
    out = (
        df.dropna(subset=["value"])
        .sort_values(["country_name", "canonical_name", "source_name", "year"])
        .groupby(["country_name", "canonical_name", "source_name"], as_index=False)
        .tail(1)
        .copy()
    )
    return out


def clean_snapshot(df: pd.DataFrame) -> pd.DataFrame:
    df = df.dropna(subset=["value"]).copy()

    source_priority = {"world_bank": 1, "imf": 2, "fred": 3}
    df["source_rank"] = df["source_name"].map(source_priority).fillna(99)

    df = (
        df.sort_values(["canonical_name", "source_rank", "year"])
        .groupby("canonical_name", as_index=False)
        .head(1)
        .copy()
    )

    df["display_name"] = df["canonical_name"].apply(pretty_name)
    return df


def build_scores(annual_df: pd.DataFrame) -> pd.DataFrame:
    latest = latest_per_country_indicator(annual_df)

    preferred_order = {"world_bank": 1, "imf": 2, "fred": 3}
    latest["source_rank"] = latest["source_name"].map(preferred_order).fillna(99)

    dedup = (
        latest.sort_values(["country_name", "canonical_name", "source_rank", "year"])
        .groupby(["country_name", "canonical_name"], as_index=False)
        .head(1)
        .copy()
    )

    pivot = dedup.pivot_table(
        index="country_name",
        columns="canonical_name",
        values="value",
        aggfunc="first",
    ).reset_index()

    pivot["growth_component"] = pivot.get("GDP Growth Annual", 0).fillna(0)
    pivot["income_component"] = pivot.get("GDP Per Capita USD", 0).fillna(0)
    pivot["employment_component"] = -pivot.get("Unemployment Rate", 0).fillna(0)

    pivot["inflation_component"] = pivot.get("Inflation CPI Annual", 0).fillna(0)
    pivot["debt_component"] = pivot.get("Gross Public Debt Percent of GDP", 0).fillna(0)
    pivot["external_component"] = -pivot.get("Current Account Percent of GDP", 0).fillna(0)

    income = pivot["income_component"].astype(float)
    if income.max() != income.min():
        pivot["income_component_scaled"] = ((income - income.min()) / (income.max() - income.min())) * 10
    else:
        pivot["income_component_scaled"] = 0.0

    pivot["opportunity_score"] = (
        pivot["growth_component"] * 0.5
        + pivot["income_component_scaled"] * 0.3
        + pivot["employment_component"] * 0.2
    )

    pivot["risk_score"] = (
        pivot["inflation_component"] * 0.45
        + pivot["debt_component"] * 0.35
        + pivot["external_component"] * 0.20
    )

    opp_q75 = pivot["opportunity_score"].quantile(0.75)
    risk_q75 = pivot["risk_score"].quantile(0.75)

    pivot["market_label"] = "Monitor"
    pivot.loc[
        (pivot["opportunity_score"] >= opp_q75) & (pivot["risk_score"] < risk_q75),
        "market_label",
    ] = "Expand"
    pivot.loc[pivot["risk_score"] >= risk_q75, "market_label"] = "High Risk"

    keep_cols = [
        "country_name",
        "opportunity_score",
        "risk_score",
        "market_label",
        "GDP Growth Annual",
        "Inflation CPI Annual",
        "Unemployment Rate",
        "GDP Per Capita USD",
        "Current Account Percent of GDP",
        "Gross Public Debt Percent of GDP",
    ]
    keep_cols = [c for c in keep_cols if c in pivot.columns]
    return pivot[keep_cols].copy()


def build_correlation_df(annual_df: pd.DataFrame) -> pd.DataFrame:
    latest = (
        annual_df.dropna(subset=["value"])
        .sort_values(["country_name", "canonical_name", "year"])
        .groupby(["country_name", "canonical_name"], as_index=False)
        .tail(1)
    )

    pivot = latest.pivot_table(
        index="country_name",
        columns="canonical_name",
        values="value",
    )

    pivot = pivot.dropna(axis=1, how="all")
    pivot = pivot.rename(columns={c: pretty_name(c) for c in pivot.columns})
    return pivot


def get_top_correlations(corr_matrix: pd.DataFrame) -> pd.DataFrame:
    corr_pairs = (
        corr_matrix.rename_axis(index="indicator_x", columns="indicator_y")
        .stack()
        .reset_index(name="correlation")
    )

    corr_pairs = corr_pairs[
        corr_pairs["indicator_x"] != corr_pairs["indicator_y"]
    ].copy()

    corr_pairs["abs_corr"] = corr_pairs["correlation"].abs()
    corr_pairs["pair_key"] = corr_pairs.apply(
        lambda r: tuple(sorted([r["indicator_x"], r["indicator_y"]])),
        axis=1,
    )
    corr_pairs = corr_pairs.drop_duplicates(subset="pair_key").drop(columns="pair_key")

    return corr_pairs.sort_values("abs_corr", ascending=False)


# =========================
# PAGE 1: MARKET INTELLIGENCE
# =========================
def page_market_intelligence(
    latest_df: pd.DataFrame,
    annual_df: pd.DataFrame,
    discrepancy_df: pd.DataFrame,
):
    st.title("Market Opportunity Scanner")
    st.caption(
        "Identify attractive expansion markets and flag markets with elevated macro risk."
    )

    scores = build_scores(annual_df)

    high_opp = scores[scores["market_label"] == "Expand"].copy()
    high_risk = scores[scores["market_label"] == "High Risk"].copy()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Markets Analysed", scores["country_name"].nunique())
    c2.metric("High Opportunity Markets", len(high_opp))
    c3.metric("High Risk Markets", len(high_risk))
    c4.metric("Cross-Source Gaps", len(discrepancy_df))

    st.subheader("Opportunity vs Risk Matrix")
    fig = px.scatter(
        scores,
        x="risk_score",
        y="opportunity_score",
        color="market_label",
        hover_name="country_name",
        size="GDP Per Capita USD" if "GDP Per Capita USD" in scores.columns else None,
        title="Markets with higher opportunity and lower risk are more attractive",
    )
    fig.update_layout(xaxis_title="Risk Score", yaxis_title="Opportunity Score", height=620)
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)

    with left:
        st.subheader("Top Expansion Markets")
        if high_opp.empty:
            st.info("No markets currently classified as Expand.")
        else:
            st.dataframe(
                high_opp.sort_values("opportunity_score", ascending=False),
                use_container_width=True,
                height=320,
            )

    with right:
        st.subheader("Highest Risk Markets")
        if high_risk.empty:
            st.info("No markets currently classified as High Risk.")
        else:
            st.dataframe(
                high_risk.sort_values("risk_score", ascending=False),
                use_container_width=True,
                height=320,
            )

    st.subheader("Market Drilldown")

    countries = safe_series(scores, "country_name")
    selected_country = st.selectbox("Select market", countries)

    country_hist = annual_df[annual_df["country_name"] == selected_country].copy()
    metric_options = [
        c for c in [
            "GDP Growth Annual",
            "Inflation CPI Annual",
            "Unemployment Rate",
            "Current Account Percent of GDP",
            "Gross Public Debt Percent of GDP",
        ]
        if c in country_hist["canonical_name"].unique()
    ]

    selected_metric = st.selectbox("Metric", metric_options)

    chart_df = country_hist[country_hist["canonical_name"] == selected_metric].copy()

    if chart_df.empty:
        st.warning("No data available for this market and metric.")
    else:
        chart_df["display_name"] = chart_df["canonical_name"].apply(pretty_name)

        fig2 = px.line(
            chart_df.sort_values("year"),
            x="year",
            y="value",
            color="source_name",
            markers=True,
            title=f"{selected_country} — {pretty_name(selected_metric)}",
        )
        fig2.update_layout(xaxis_title="", yaxis_title="Value", height=500)
        st.plotly_chart(fig2, use_container_width=True)

        latest_values = (
            chart_df.dropna(subset=["value"])
            .sort_values(["source_name", "year"])
            .groupby("source_name", as_index=False)
            .tail(1)
        )

        if not latest_values.empty:
            cols = st.columns(len(latest_values))
            for i, (_, row) in enumerate(latest_values.iterrows()):
                cols[i].metric(
                    f"{row['source_name']} latest",
                    f"{fmt_num(row['value'])} {row['unit']}",
                    delta=f"{int(row['year'])}",
                )

    st.subheader("Latest Macro Snapshot")
    latest_country = latest_df[latest_df["country_name"] == selected_country].copy()
    latest_country = clean_snapshot(latest_country)

    st.dataframe(
        latest_country[
            ["display_name", "source_name", "year", "value", "unit", "is_estimate"]
        ].rename(columns={"display_name": "indicator"}),
        use_container_width=True,
        height=340,
    )

    # =========================
    # CORRELATION ANALYSIS
    # =========================
    st.markdown("---")
    st.subheader("Macro Relationship Analysis")

    corr_df = build_correlation_df(annual_df)

    if not corr_df.empty and corr_df.shape[1] > 2:
        corr_matrix = corr_df.corr()

        st.markdown("### Correlation Matrix")
        fig_corr = px.imshow(
            corr_matrix,
            text_auto=".2f",
            color_continuous_scale="RdBu_r",
            aspect="auto",
        )
        fig_corr.update_layout(
            height=950,
            margin=dict(l=50, r=50, t=50, b=50),
        )
        fig_corr.update_xaxes(tickangle=45)
        st.plotly_chart(fig_corr, use_container_width=True)

        top_corr = get_top_correlations(corr_matrix).head(10)

        st.markdown("### Strongest Indicator Relationships")
        st.dataframe(top_corr, use_container_width=True)

        st.markdown("### Compare Two Indicators")

        indicator_options = corr_df.columns.tolist()

        col_x, col_y = st.columns(2)

        with col_x:
            x_var = st.selectbox(
                "X-axis indicator",
                options=indicator_options,
                index=0,
                key="corr_x",
            )

        with col_y:
            default_y_index = 1 if len(indicator_options) > 1 else 0
            y_var = st.selectbox(
                "Y-axis indicator",
                options=indicator_options,
                index=default_y_index,
                key="corr_y",
            )

        if x_var == y_var:
            st.warning("Choose two different indicators for comparison.")
        else:
            fig_scatter = px.scatter(
                corr_df,
                x=x_var,
                y=y_var,
                hover_name=corr_df.index,
                title=f"{x_var} vs {y_var}",
            )
            fig_scatter.update_layout(height=560)
            st.plotly_chart(fig_scatter, use_container_width=True)

    else:
        st.info("Not enough data to compute correlations.")


# =========================
# PAGE 2: DATA & SYSTEM HEALTH
# =========================
def page_system_health(
    discrepancy_df: pd.DataFrame,
    audit_df: pd.DataFrame,
    fred_df: pd.DataFrame,
):
    st.title("Data & System Health")
    st.caption(
        "Confirm the warehouse is healthy, data is loading, and source differences are visible."
    )

    latest_audit = audit_df.iloc[0] if not audit_df.empty else None

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Audit Records", len(audit_df))
    c2.metric("Sources Seen", audit_df["source_name"].nunique() if not audit_df.empty else 0)
    c3.metric("Latest Run Status", latest_audit["status"] if latest_audit is not None else "—")
    c4.metric("FRED High-Frequency Rows", len(fred_df))

    st.subheader("Pipeline Performance")
    if not audit_df.empty:
        perf = (
            audit_df.groupby(["source_name", "pipeline_stage"], as_index=False)[
                ["rows_loaded", "rows_rejected"]
            ]
            .sum()
            .fillna(0)
        )

        fig = px.bar(
            perf,
            x="source_name",
            y="rows_loaded",
            color="pipeline_stage",
            barmode="group",
            title="Rows Loaded by Source and Stage",
        )
        fig.update_layout(height=520)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Largest Source Discrepancies")
    if discrepancy_df.empty:
        st.info("No discrepancy rows available.")
    else:
        top_discrepancies = discrepancy_df.head(20).copy()
        top_discrepancies["display_name"] = top_discrepancies["canonical_name"].apply(pretty_name)

        fig2 = px.bar(
            top_discrepancies.sort_values("absolute_difference"),
            x="absolute_difference",
            y="country_name",
            color="display_name",
            orientation="h",
            title="Top World Bank vs IMF Differences",
        )
        fig2.update_layout(xaxis_title="Absolute Difference", yaxis_title="", height=620)
        st.plotly_chart(fig2, use_container_width=True)

        display_df = discrepancy_df.copy()
        display_df["indicator"] = display_df["canonical_name"].apply(pretty_name)

        st.dataframe(
            display_df[
                [
                    "country_name",
                    "indicator",
                    "year",
                    "world_bank_value",
                    "imf_value",
                    "absolute_difference",
                    "unit",
                ]
            ],
            use_container_width=True,
            height=320,
        )

    st.subheader("Audit Trail")
    st.dataframe(audit_df, use_container_width=True, height=320)


# =========================
# MAIN
# =========================
def main():
    try:
        latest_df = load_latest_snapshot()
        annual_df = load_annual_snapshot()
        discrepancy_df = load_discrepancy()
        fred_df = load_fred_monthly()
        audit_df = load_audit()
    except Exception as exc:
        st.error(str(exc))
        st.stop()

    tab1, tab2 = st.tabs(["Market Intelligence", "Data & System Health"])

    with tab1:
        page_market_intelligence(latest_df, annual_df, discrepancy_df)

    with tab2:
        page_system_health(discrepancy_df, audit_df, fred_df)


if __name__ == "__main__":
    main()
