from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


APP_FILE = Path(__file__).resolve()
FRONTEND_ROOT = APP_FILE.parents[1]
REPO_ROOT = APP_FILE.parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"

for env_path in (REPO_ROOT / ".env", BACKEND_ROOT / ".env", FRONTEND_ROOT / ".env"):
    if env_path.exists():
        load_dotenv(env_path, override=False)

st.set_page_config(
    page_title="GEIS Executive Console",
    page_icon="🌐",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root {
        --paper: #f6f0e8;
        --ink: #1c1f1e;
        --accent: #0f766e;
        --warn: #c96a2b;
        --risk: #a33c32;
        --card: #fffaf4;
        --line: #d7cfc1;
    }
    .stApp {
        background:
            radial-gradient(circle at top left, rgba(15,118,110,0.10), transparent 28%),
            radial-gradient(circle at top right, rgba(201,106,43,0.10), transparent 24%),
            linear-gradient(180deg, #f3ede4 0%, #f8f5ef 55%, #f2ece3 100%);
        color: var(--ink);
    }
    .hero-card, .signal-card {
        background: var(--card);
        border: 1px solid var(--line);
        border-radius: 18px;
        padding: 1rem 1.1rem;
        box-shadow: 0 12px 30px rgba(69, 56, 38, 0.06);
    }
    .eyebrow {
        text-transform: uppercase;
        letter-spacing: 0.16em;
        font-size: 0.74rem;
        color: #5c665f;
        margin-bottom: 0.35rem;
    }
    .hero-title {
        font-size: 2.3rem;
        line-height: 1.05;
        margin: 0;
        color: #142321;
    }
    .hero-copy {
        font-size: 1rem;
        color: #4b544d;
        margin-top: 0.75rem;
    }
    .metric-label {
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #6a6f68;
        margin-bottom: 0.25rem;
    }
    .metric-value {
        font-size: 1.85rem;
        font-weight: 700;
        color: #18211d;
    }
    .metric-note {
        font-size: 0.86rem;
        color: #68746b;
        margin-top: 0.25rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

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

PROFILE_WEIGHTS = {
    "Balanced": {"growth": 0.45, "income": 0.25, "employment": 0.15, "inflation": 0.25, "debt": 0.20, "external": 0.15, "confidence": 0.15},
    "Growth": {"growth": 0.60, "income": 0.25, "employment": 0.15, "inflation": 0.20, "debt": 0.15, "external": 0.10, "confidence": 0.10},
    "Defensive": {"growth": 0.30, "income": 0.20, "employment": 0.10, "inflation": 0.30, "debt": 0.25, "external": 0.20, "confidence": 0.20},
    "Emerging Markets": {"growth": 0.55, "income": 0.20, "employment": 0.15, "inflation": 0.20, "debt": 0.15, "external": 0.15, "confidence": 0.15},
}


def pretty_name(name: str) -> str:
    return DISPLAY_NAME_MAP.get(name, name)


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
        raise RuntimeError(
            "Missing database configuration: "
            + ", ".join(missing)
            + ". Add them to repo-root .env or backend/.env."
        )
    try:
        int(settings["POSTGRES_PORT"])
    except ValueError as exc:
        raise RuntimeError("POSTGRES_PORT must be a valid integer.") from exc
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
    with get_cached_engine().connect() as conn:
        return pd.read_sql(text(query), conn, params=params or {})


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


def latest_per_country_indicator(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.dropna(subset=["value"])
        .sort_values(["country_name", "canonical_name", "source_name", "year"])
        .groupby(["country_name", "canonical_name", "source_name"], as_index=False)
        .tail(1)
        .copy()
    )


def normalize_to_100(series: pd.Series, invert: bool = False) -> pd.Series:
    clean = pd.to_numeric(series, errors="coerce")
    if clean.notna().sum() == 0:
        return pd.Series(50.0, index=series.index)
    min_val = clean.min()
    max_val = clean.max()
    if pd.isna(min_val) or pd.isna(max_val) or min_val == max_val:
        base = pd.Series(50.0, index=series.index)
    else:
        base = ((clean - min_val) / (max_val - min_val)) * 100
    if invert:
        base = 100 - base
    return base.fillna(50.0)


def describe_market(row: pd.Series) -> str:
    reasons: list[str] = []
    if row["recommendation"] == "Prioritize":
        reasons.append("strong opportunity profile")
    if row["risk_score"] >= 65:
        reasons.append("elevated macro risk")
    if row["confidence_score"] < 55:
        reasons.append("weaker evidence quality")
    if row["avg_discrepancy"] > 5:
        reasons.append("material source disagreement")
    if row["estimate_share"] > 0.25:
        reasons.append("heavy estimate usage")
    if not reasons:
        reasons.append("balanced signal mix")
    return ", ".join(reasons)


def build_market_frame(annual_df: pd.DataFrame, discrepancy_df: pd.DataFrame, profile_name: str) -> pd.DataFrame:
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
    counts = dedup.groupby("country_name").size().rename("indicator_count")
    source_coverage = dedup.groupby("country_name")["source_name"].nunique().rename("source_coverage")
    estimate_share = dedup.groupby("country_name")["is_estimate"].mean().fillna(0).rename("estimate_share")
    latest_year = dedup.groupby("country_name")["year"].max().rename("latest_year")
    discrepancy_avg = discrepancy_df.groupby("country_name")["absolute_difference"].mean().rename("avg_discrepancy")
    pivot = (
        pivot.set_index("country_name")
        .join(counts)
        .join(source_coverage)
        .join(estimate_share)
        .join(latest_year)
        .join(discrepancy_avg)
        .reset_index()
    )
    pivot["avg_discrepancy"] = pivot["avg_discrepancy"].fillna(0.0)
    pivot["indicator_count"] = pivot["indicator_count"].fillna(0)
    pivot["source_coverage"] = pivot["source_coverage"].fillna(0)
    pivot["estimate_share"] = pivot["estimate_share"].fillna(0.0)
    pivot["growth_score"] = normalize_to_100(pivot.get("GDP Growth Annual", pd.Series(index=pivot.index)))
    pivot["income_score"] = normalize_to_100(pivot.get("GDP Per Capita USD", pd.Series(index=pivot.index)))
    pivot["employment_score"] = normalize_to_100(pivot.get("Unemployment Rate", pd.Series(index=pivot.index)), invert=True)
    pivot["inflation_risk"] = normalize_to_100(pivot.get("Inflation CPI Annual", pd.Series(index=pivot.index)))
    pivot["debt_risk"] = normalize_to_100(pivot.get("Gross Public Debt Percent of GDP", pd.Series(index=pivot.index)))
    pivot["external_risk"] = normalize_to_100(pivot.get("Current Account Percent of GDP", pd.Series(index=pivot.index)), invert=True)
    pivot["coverage_score"] = ((pivot["indicator_count"] / pivot["indicator_count"].max()) * 100).fillna(0)
    pivot["source_score"] = (pivot["source_coverage"] / 3) * 100
    pivot["estimate_penalty"] = (1 - pivot["estimate_share"]) * 100
    pivot["discrepancy_score"] = normalize_to_100(pivot["avg_discrepancy"], invert=True)
    pivot["confidence_score"] = (
        pivot["coverage_score"] * 0.35
        + pivot["source_score"] * 0.25
        + pivot["estimate_penalty"] * 0.20
        + pivot["discrepancy_score"] * 0.20
    ).round(1)
    weights = PROFILE_WEIGHTS[profile_name]
    pivot["opportunity_score"] = (
        pivot["growth_score"] * weights["growth"]
        + pivot["income_score"] * weights["income"]
        + pivot["employment_score"] * weights["employment"]
    ).round(1)
    pivot["risk_score"] = (
        pivot["inflation_risk"] * weights["inflation"]
        + pivot["debt_risk"] * weights["debt"]
        + pivot["external_risk"] * weights["external"]
    ).round(1)
    pivot["executive_score"] = (
        pivot["opportunity_score"] * 0.55
        + (100 - pivot["risk_score"]) * 0.30
        + pivot["confidence_score"] * weights["confidence"]
    ).round(1)
    opp_q75 = pivot["executive_score"].quantile(0.75)
    risk_q75 = pivot["risk_score"].quantile(0.75)
    conf_q40 = pivot["confidence_score"].quantile(0.40)
    pivot["recommendation"] = "Monitor"
    pivot.loc[
        (pivot["executive_score"] >= opp_q75)
        & (pivot["risk_score"] < risk_q75)
        & (pivot["confidence_score"] >= conf_q40),
        "recommendation",
    ] = "Prioritize"
    pivot.loc[pivot["risk_score"] >= risk_q75, "recommendation"] = "Risk Watch"
    pivot.loc[pivot["confidence_score"] < conf_q40, "recommendation"] = "Validate First"
    pivot["watch_reason"] = pivot.apply(describe_market, axis=1)
    return pivot.sort_values(["executive_score", "confidence_score"], ascending=[False, False])


def fmt_num(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    value = float(value)
    if abs(value) >= 1000:
        return f"{value:,.1f}"
    return f"{value:.1f}"


def metric_card(label: str, value: str, note: str) -> None:
    st.markdown(
        f"""
        <div class="signal-card">
          <div class="metric-label">{label}</div>
          <div class="metric-value">{value}</div>
          <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header(profile_name: str, market_df: pd.DataFrame) -> None:
    prioritize_count = int((market_df["recommendation"] == "Prioritize").sum())
    risk_count = int((market_df["recommendation"] == "Risk Watch").sum())
    validate_count = int((market_df["recommendation"] == "Validate First").sum())
    avg_confidence = market_df["confidence_score"].mean()
    left, right = st.columns([1.5, 1])
    with left:
        st.markdown(
            f"""
            <div class="hero-card">
              <div class="eyebrow">Executive Decision Console</div>
              <h1 class="hero-title">Market Prioritization, Confidence, and Trust in one surface.</h1>
              <div class="hero-copy">
                This concept version reframes the project around executive action. It adds recommendation logic,
                evidence confidence, and governance-facing context using the same underlying warehouse.
                Active strategy profile: <strong>{profile_name}</strong>.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        a, b = st.columns(2)
        with a:
            metric_card("Prioritize", str(prioritize_count), "Markets that combine opportunity, lower risk, and acceptable trust.")
        with b:
            metric_card("Risk Watch", str(risk_count), "Markets with elevated macro risk under this strategy profile.")
        c, d = st.columns(2)
        with c:
            metric_card("Validate First", str(validate_count), "Markets that may be attractive but need stronger evidence.")
        with d:
            metric_card("Avg Confidence", fmt_num(avg_confidence), "Average evidence quality across the active market frame.")


def render_watchlist(market_df: pd.DataFrame) -> None:
    st.subheader("Executive Watchlist")
    display_df = market_df[
        [
            "country_name",
            "recommendation",
            "executive_score",
            "opportunity_score",
            "risk_score",
            "confidence_score",
            "watch_reason",
        ]
    ].rename(
        columns={
            "country_name": "Market",
            "recommendation": "Recommendation",
            "executive_score": "Executive Score",
            "opportunity_score": "Opportunity",
            "risk_score": "Risk",
            "confidence_score": "Confidence",
            "watch_reason": "Why It Matters",
        }
    )
    st.dataframe(display_df, use_container_width=True, height=420)


def render_map(market_df: pd.DataFrame) -> None:
    st.subheader("Portfolio Positioning")
    fig = px.scatter(
        market_df,
        x="risk_score",
        y="opportunity_score",
        size="confidence_score",
        color="recommendation",
        hover_name="country_name",
        hover_data={
            "executive_score": True,
            "confidence_score": True,
            "risk_score": True,
            "opportunity_score": True,
        },
        color_discrete_map={
            "Prioritize": "#0f766e",
            "Monitor": "#8c7b5d",
            "Risk Watch": "#a33c32",
            "Validate First": "#c96a2b",
        },
    )
    fig.update_layout(
        height=560,
        xaxis_title="Risk Score",
        yaxis_title="Opportunity Score",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,250,244,0.6)",
    )
    st.plotly_chart(fig, use_container_width=True)


def render_country_brief(market_df: pd.DataFrame, annual_df: pd.DataFrame, discrepancy_df: pd.DataFrame) -> None:
    st.subheader("Executive Market Brief")
    options = market_df["country_name"].tolist()
    selected_country = st.selectbox("Select market", options)
    row = market_df.loc[market_df["country_name"] == selected_country].iloc[0]
    country_hist = annual_df[annual_df["country_name"] == selected_country].copy()
    country_disc = discrepancy_df[discrepancy_df["country_name"] == selected_country].copy()
    left, right = st.columns([1.15, 0.85])
    with left:
        st.markdown(
            f"""
            <div class="hero-card">
              <div class="eyebrow">{selected_country}</div>
              <h2 style="margin:0;color:#162320;">{row['recommendation']}</h2>
              <p class="hero-copy">
                Executive score: <strong>{fmt_num(row['executive_score'])}</strong>.
                Confidence: <strong>{fmt_num(row['confidence_score'])}</strong>.
                Primary read: {row['watch_reason']}.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        metric_candidates = [
            "GDP Growth Annual",
            "Inflation CPI Annual",
            "Unemployment Rate",
            "Current Account Percent of GDP",
            "Gross Public Debt Percent of GDP",
        ]
        available = [m for m in metric_candidates if m in country_hist["canonical_name"].unique()]
        selected_metric = st.selectbox("Trend focus", available)
        chart_df = country_hist[country_hist["canonical_name"] == selected_metric].copy()
        fig = px.line(
            chart_df.sort_values("year"),
            x="year",
            y="value",
            color="source_name",
            markers=True,
            title=f"{selected_country} — {pretty_name(selected_metric)}",
        )
        fig.update_layout(
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,250,244,0.6)",
        )
        st.plotly_chart(fig, use_container_width=True)
    with right:
        metric_card("Opportunity", fmt_num(row["opportunity_score"]), "Higher indicates stronger expansion conditions.")
        metric_card("Risk", fmt_num(row["risk_score"]), "Higher indicates more macro stress.")
        metric_card("Confidence", fmt_num(row["confidence_score"]), "Combines coverage, source depth, estimates, and discrepancies.")
        metric_card("Source Gap", fmt_num(row["avg_discrepancy"]), "Average World Bank vs IMF gap where overlap exists.")
        st.markdown("##### Market Brief")
        st.markdown(
            "\n".join(
                [
                    f"- Recommendation: `{row['recommendation']}`",
                    f"- Latest year observed: `{int(row['latest_year']) if pd.notna(row['latest_year']) else '—'}`",
                    f"- Source coverage: `{int(row['source_coverage'])}` source(s)",
                    f"- Indicator coverage: `{int(row['indicator_count'])}` indicators",
                    f"- Estimate share: `{row['estimate_share'] * 100:.1f}%`",
                ]
            )
        )
        if not country_disc.empty:
            st.markdown("##### Largest Source Gaps")
            gap_df = (
                country_disc.sort_values("absolute_difference", ascending=False)
                .head(5)[["canonical_name", "year", "absolute_difference"]]
                .rename(columns={"canonical_name": "Indicator", "year": "Year", "absolute_difference": "Gap"})
            )
            gap_df["Indicator"] = gap_df["Indicator"].map(pretty_name)
            st.dataframe(gap_df, use_container_width=True, height=220)


def render_trust_view(audit_df: pd.DataFrame, discrepancy_df: pd.DataFrame, market_df: pd.DataFrame) -> None:
    st.subheader("Trust, Governance, and Readiness")
    top = audit_df.head(1)
    latest_status = top["status"].iloc[0] if not top.empty else "—"
    latest_ts = top["run_ts"].iloc[0] if not top.empty else "—"
    latest_duration = top["duration_seconds"].iloc[0] if not top.empty else None
    a, b, c = st.columns(3)
    with a:
        metric_card("Latest Pipeline Status", str(latest_status), f"Most recent audit run timestamp: {latest_ts}")
    with b:
        metric_card("Latest Duration", fmt_num(latest_duration), "Duration in seconds from the most recent audit record.")
    with c:
        metric_card(
            "Markets With Lower Confidence",
            str(int((market_df["confidence_score"] < 55).sum())),
            "Candidates for stewardship review before action.",
        )
    left, right = st.columns([1.15, 0.85])
    with left:
        audit_rollup = (
            audit_df.groupby(["source_name", "pipeline_stage"], as_index=False)[["rows_loaded", "rows_rejected"]]
            .sum()
            .fillna(0)
        )
        fig = px.bar(
            audit_rollup,
            x="source_name",
            y="rows_loaded",
            color="pipeline_stage",
            barmode="group",
            title="Rows Loaded by Source and Pipeline Stage",
        )
        fig.update_layout(
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,250,244,0.6)",
        )
        st.plotly_chart(fig, use_container_width=True)
    with right:
        top_gaps = discrepancy_df.head(10).copy()
        top_gaps["display_name"] = top_gaps["canonical_name"].map(pretty_name)
        fig2 = px.bar(
            top_gaps.sort_values("absolute_difference"),
            x="absolute_difference",
            y="country_name",
            color="display_name",
            orientation="h",
            title="Largest Source Discrepancies",
        )
        fig2.update_layout(
            height=420,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,250,244,0.6)",
            xaxis_title="Absolute Difference",
            yaxis_title="",
        )
        st.plotly_chart(fig2, use_container_width=True)
    st.markdown("##### Governance Signals")
    st.markdown(
        """
        - Recommendation outputs are derived from warehouse marts, not ad hoc raw source pulls.
        - Confidence combines source coverage, indicator coverage, estimate share, and cross-source discrepancy.
        - Markets labeled `Validate First` are intentionally held back from a stronger recommendation until evidence improves.
        - This concept is AI-ready only through curated marts and evidence views, not unrestricted table access.
        """
    )


def render_ai_ready(market_df: pd.DataFrame, profile_name: str) -> None:
    st.subheader("AI-Ready Experience")
    selected = market_df.head(3)[["country_name", "recommendation", "watch_reason", "confidence_score"]].copy()
    selected["confidence_score"] = selected["confidence_score"].map(fmt_num)
    left, right = st.columns([1.05, 0.95])
    with left:
        st.markdown("##### Example Safe Assistant Outputs")
        for _, row in selected.iterrows():
            st.markdown(
                f"""
                <div class="signal-card" style="margin-bottom:0.75rem;">
                  <div class="metric-label">Executive Brief Candidate</div>
                  <div style="font-size:1.05rem;font-weight:700;color:#17211d;">{row['country_name']}</div>
                  <div class="metric-note">
                    Recommendation: {row['recommendation']} | Confidence: {row['confidence_score']}
                  </div>
                  <div style="margin-top:0.55rem;color:#4f5951;">
                    {row['watch_reason'].capitalize()}. In a safe copilot implementation, every statement here would
                    be grounded in approved marts and returned with citations.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    with right:
        fig = go.Figure(
            data=[
                go.Table(
                    header=dict(values=["AI Capability", "Safe Scope", "Why It Matters"], fill_color="#d9efe9", align="left"),
                    cells=dict(
                        values=[
                            ["Executive briefs", "Constrained Q&A", "Score change explanations", "Discrepancy narratives"],
                            ["Approved marts with citations", "Prepared evidence views only", "Current vs prior published runs", "Cross-source comparison mart"],
                            ["Leadership-ready narrative output", "Safe analyst self-service", "Transparent recommendation changes", "Better stewardship workflow"],
                        ],
                        fill_color="#fffaf4",
                        align="left",
                    ),
                )
            ]
        )
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)
    st.markdown(
        f"""
        ##### Active Concept Stance

        - Strategy profile in use: `{profile_name}`
        - AI should summarize and explain approved facts, not invent or overreach
        - Answers should cite marts, respect guardrails, and refuse unsupported requests
        """
    )


def main() -> None:
    st.sidebar.title("Console Settings")
    profile_name = st.sidebar.selectbox("Strategy profile", list(PROFILE_WEIGHTS.keys()), index=0)
    st.sidebar.caption("This file is a parallel concept app for comparing product direction.")
    try:
        latest_df = load_latest_snapshot()
        annual_df = load_annual_snapshot()
        discrepancy_df = load_discrepancy()
        fred_df = load_fred_monthly()
        audit_df = load_audit()
    except Exception as exc:
        st.error(str(exc))
        st.stop()
    market_df = build_market_frame(annual_df, discrepancy_df, profile_name)
    render_header(profile_name, market_df)
    tab1, tab2, tab3, tab4 = st.tabs(["Executive Briefing", "Market Prioritization", "Trust Layer", "AI-Ready Direction"])
    with tab1:
        render_watchlist(market_df)
        render_country_brief(market_df, annual_df, discrepancy_df)
    with tab2:
        render_map(market_df)
        st.subheader("Latest Decision Snapshot")
        snapshot = latest_df.copy()
        snapshot["display_name"] = snapshot["canonical_name"].map(pretty_name)
        st.dataframe(
            snapshot[["country_name", "display_name", "source_name", "year", "value", "unit", "is_estimate"]]
            .rename(columns={"country_name": "Market", "display_name": "Indicator"}),
            use_container_width=True,
            height=380,
        )
    with tab3:
        render_trust_view(audit_df, discrepancy_df, market_df)
        st.subheader("FRED Monitoring Surface")
        fred_rollup = fred_df.sort_values("full_date").groupby("canonical_name", as_index=False).tail(18).copy()
        fred_rollup["display_name"] = fred_rollup["canonical_name"].map(pretty_name)
        fig = px.line(
            fred_rollup,
            x="full_date",
            y="value",
            color="display_name",
            title="Recent High-Frequency Macro Signals",
        )
        fig.update_layout(
            height=460,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,250,244,0.6)",
            xaxis_title="",
            yaxis_title="Value",
        )
        st.plotly_chart(fig, use_container_width=True)
    with tab4:
        render_ai_ready(market_df, profile_name)
        st.markdown("##### Blueprint")
        st.markdown(
            f"See [docs/top_1_percent_blueprint.md]({(REPO_ROOT / 'docs' / 'top_1_percent_blueprint.md').as_posix()}) for the full roadmap."
        )


if __name__ == "__main__":
    main()
