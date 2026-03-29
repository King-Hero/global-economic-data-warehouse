from __future__ import annotations

import os

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


load_dotenv()

st.set_page_config(
    page_title="GEDW | Market Opportunity Scanner",
    page_icon="🌍",
    layout="wide",
)


# =========================
# CONNECTION
# =========================
def get_engine():
    db_url = (
        f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}"
        f"/{os.getenv('POSTGRES_DB')}"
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


def build_scores(annual_df: pd.DataFrame) -> pd.DataFrame:
    latest = latest_per_country_indicator(annual_df)

    # Prefer WB for structural indicators, fall back to IMF where WB not available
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

    # Opportunity components
    pivot["growth_component"] = pivot.get("GDP Growth Annual", 0).fillna(0)
    pivot["income_component"] = pivot.get("GDP Per Capita USD", 0).fillna(0)
    pivot["employment_component"] = -pivot.get("Unemployment Rate", 0).fillna(0)

    # Risk components
    pivot["inflation_component"] = pivot.get("Inflation CPI Annual", 0).fillna(0)
    pivot["debt_component"] = pivot.get("Gross Public Debt Percent of GDP", 0).fillna(0)
    pivot["external_component"] = -pivot.get("Current Account Percent of GDP", 0).fillna(0)

    # Normalize broad-scale metrics
    if "income_component" in pivot:
        income = pivot["income_component"].astype(float)
        if income.max() != income.min():
            pivot["income_component_scaled"] = ((income - income.min()) / (income.max() - income.min())) * 10
        else:
            pivot["income_component_scaled"] = 0.0
    else:
        pivot["income_component_scaled"] = 0.0

    # Scores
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

    # Labels
    opp_q75 = pivot["opportunity_score"].quantile(0.75)
    risk_q75 = pivot["risk_score"].quantile(0.75)

    pivot["market_label"] = "Monitor"
    pivot.loc[
        (pivot["opportunity_score"] >= opp_q75) & (pivot["risk_score"] < risk_q75),
        "market_label",
    ] = "Expand"
    pivot.loc[pivot["risk_score"] >= risk_q75, "market_label"] = "High Risk"

    # Keep key metrics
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
        "For strategy teams: identify attractive expansion markets and flag markets with elevated macro risk."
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
    fig.update_layout(xaxis_title="Risk Score", yaxis_title="Opportunity Score")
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
        fig2 = px.line(
            chart_df.sort_values("year"),
            x="year",
            y="value",
            color="source_name",
            markers=True,
            title=f"{selected_country} — {selected_metric}",
        )
        fig2.update_layout(xaxis_title="", yaxis_title="Value")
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
    latest_country = latest_country.sort_values(["canonical_name", "source_name"])
    st.dataframe(
        latest_country[
            ["canonical_name", "source_name", "year", "value", "unit", "is_estimate"]
        ],
        use_container_width=True,
        height=340,
    )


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
        "For technical teams: confirm the warehouse is healthy, data is loading, and source differences are visible."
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
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Largest Source Discrepancies")
    if discrepancy_df.empty:
        st.info("No discrepancy rows available.")
    else:
        top_discrepancies = discrepancy_df.head(20).copy()
        fig2 = px.bar(
            top_discrepancies.sort_values("absolute_difference"),
            x="absolute_difference",
            y="country_name",
            color="canonical_name",
            orientation="h",
            title="Top World Bank vs IMF Differences",
        )
        fig2.update_layout(xaxis_title="Absolute Difference", yaxis_title="")
        st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(
            discrepancy_df[
                [
                    "country_name",
                    "canonical_name",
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
    latest_df = load_latest_snapshot()
    annual_df = load_annual_snapshot()
    discrepancy_df = load_discrepancy()
    fred_df = load_fred_monthly()
    audit_df = load_audit()

    tab1, tab2 = st.tabs(["Market Intelligence", "Data & System Health"])

    with tab1:
        page_market_intelligence(latest_df, annual_df, discrepancy_df)

    with tab2:
        page_system_health(discrepancy_df, audit_df, fred_df)


if __name__ == "__main__":
    main()
