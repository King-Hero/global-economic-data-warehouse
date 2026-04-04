from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from requests import HTTPError

try:
    from frontend.dashboard.api_client import api_get, api_post, get_api_base_url
except ModuleNotFoundError:
    from api_client import api_get, api_post, get_api_base_url


st.set_page_config(
    page_title="GEIS Product Console",
    page_icon="📊",
    layout="wide",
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
    "Yield Spread 10Y Minus 2Y": "Yield Spread 10Y-2Y",
}

KEY_INDICATORS = [
    "GDP_GROWTH_ANNUAL",
    "INFLATION_CPI_ANNUAL",
    "UNEMPLOYMENT_RATE",
    "CURRENT_ACCOUNT_PCT_GDP",
    "GROSS_PUBLIC_DEBT_PCT_GDP",
    "FISCAL_BALANCE_PCT_GDP",
    "TRADE_PCT_GDP",
    "FDI_INFLOWS_PCT_GDP",
]


def pretty_name(name: str) -> str:
    return DISPLAY_NAME_MAP.get(name, name)


def fmt_num(value) -> str:
    if pd.isna(value):
        return "-"
    value = float(value)
    if abs(value) >= 1000:
        return f"{value:,.1f}"
    return f"{value:.2f}"


def pipeline_status_label(status: str | None) -> str:
    if not status:
        return "-"
    return str(status).replace("_", " ").title()


def normalize_series(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    series = pd.to_numeric(series, errors="coerce").fillna(series.median() if not series.dropna().empty else 0.0)
    if series.nunique(dropna=False) <= 1:
        base = pd.Series(50.0, index=series.index)
    else:
        base = series.rank(pct=True) * 100
    return base if higher_is_better else 100 - base


@st.cache_data(ttl=300)
def load_health() -> dict:
    return api_get("/health")


@st.cache_data(ttl=300)
def load_system_health() -> dict:
    return api_get("/system/health")


@st.cache_data(ttl=300)
def load_countries() -> list[dict]:
    return api_get("/countries")


@st.cache_data(ttl=300)
def load_indicators() -> list[dict]:
    return api_get("/indicators")


@st.cache_data(ttl=300)
def load_latest_snapshot() -> pd.DataFrame:
    payload = api_get("/datamarts/mart_latest_by_country", params={"limit": 500})
    df = pd.DataFrame(payload["rows"])
    if not df.empty:
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df


@st.cache_data(ttl=300)
def load_annual_snapshot() -> pd.DataFrame:
    payload = api_get("/datamarts/mart_annual_snapshot", params={"limit": 5000})
    df = pd.DataFrame(payload["rows"])
    if not df.empty:
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df


@st.cache_data(ttl=300)
def load_discrepancy() -> pd.DataFrame:
    payload = api_get("/datamarts/mart_source_discrepancy", params={"limit": 500})
    df = pd.DataFrame(payload["rows"])
    if not df.empty:
        df["absolute_difference"] = pd.to_numeric(df["absolute_difference"], errors="coerce")
    return df


@st.cache_data(ttl=300)
def load_country_profile(country_code: str) -> dict:
    return api_get(f"/country/{country_code}/profile")


def build_country_lookup(countries: list[dict]) -> dict[str, str]:
    return {item["code"]: item["name"] for item in countries}


def build_scorecard(latest_df: pd.DataFrame) -> pd.DataFrame:
    if latest_df.empty:
        return pd.DataFrame()

    df = latest_df.copy()
    source_priority = {"world_bank": 1, "imf": 2, "fred": 3}
    df["source_rank"] = df["source_name"].map(source_priority).fillna(99)
    df = (
        df.sort_values(["iso3", "canonical_code", "source_rank", "year"])
        .groupby(["iso3", "country_name", "region", "canonical_code"], as_index=False)
        .head(1)
        .copy()
    )

    pivot = df.pivot_table(
        index=["iso3", "country_name", "region"],
        columns="canonical_code",
        values="value",
        aggfunc="first",
    ).reset_index()

    def series_or_zero(column_name: str) -> pd.Series:
        if column_name not in pivot.columns:
            return pd.Series(0.0, index=pivot.index, dtype="float64")
        return pd.to_numeric(pivot[column_name], errors="coerce").fillna(0.0)

    opportunity = (
        normalize_series(series_or_zero("GDP_GROWTH_ANNUAL"), higher_is_better=True) * 0.35
        + normalize_series(series_or_zero("GDP_PER_CAPITA_USD"), higher_is_better=True) * 0.20
        + normalize_series(series_or_zero("FDI_INFLOWS_PCT_GDP"), higher_is_better=True) * 0.20
        + normalize_series(series_or_zero("TRADE_PCT_GDP"), higher_is_better=True) * 0.15
        + normalize_series(series_or_zero("UNEMPLOYMENT_RATE"), higher_is_better=False) * 0.10
    )
    risk = (
        normalize_series(series_or_zero("INFLATION_CPI_ANNUAL"), higher_is_better=False) * 0.30
        + normalize_series(series_or_zero("GROSS_PUBLIC_DEBT_PCT_GDP"), higher_is_better=False) * 0.30
        + normalize_series(series_or_zero("CURRENT_ACCOUNT_PCT_GDP"), higher_is_better=True) * 0.20
        + normalize_series(series_or_zero("FISCAL_BALANCE_PCT_GDP"), higher_is_better=True) * 0.20
    )

    coverage = df.groupby("iso3")["canonical_code"].nunique()
    sources = df.groupby("iso3")["source_name"].nunique()
    pivot["coverage_score"] = pivot["iso3"].map((coverage / max(coverage.max(), 1) * 100).to_dict()).fillna(0.0)
    pivot["source_score"] = pivot["iso3"].map((sources / 3 * 100).to_dict()).fillna(0.0)
    pivot["evidence_score"] = pivot["coverage_score"] * 0.6 + pivot["source_score"] * 0.4
    pivot["opportunity_score"] = opportunity.round(2)
    pivot["risk_score"] = (100 - risk).round(2)
    pivot["executive_score"] = (pivot["opportunity_score"] * 0.65 + (100 - pivot["risk_score"]) * 0.35).round(2)

    exec_q75 = pivot["executive_score"].quantile(0.75)
    risk_q75 = pivot["risk_score"].quantile(0.75)
    evidence_q40 = pivot["evidence_score"].quantile(0.40)

    pivot["signal"] = "Monitor"
    pivot.loc[pivot["executive_score"] >= exec_q75, "signal"] = "Prioritize"
    pivot.loc[pivot["risk_score"] >= risk_q75, "signal"] = "Risk Watch"
    pivot.loc[pivot["evidence_score"] < evidence_q40, "signal"] = "Validate First"

    pivot["management_note"] = "Maintain monitoring cadence."
    pivot.loc[pivot["signal"] == "Prioritize", "management_note"] = "Advance strategic engagement and commit diligence resources."
    pivot.loc[pivot["signal"] == "Risk Watch", "management_note"] = "Escalate macro monitoring and test downside assumptions."
    pivot.loc[pivot["signal"] == "Validate First", "management_note"] = "Strengthen evidence coverage before making a strategic call."
    return pivot.sort_values(["signal", "executive_score"], ascending=[True, False]).reset_index(drop=True)


def build_plain_english_brief(score_df: pd.DataFrame, annual_df: pd.DataFrame) -> tuple[list[str], list[str]]:
    ups: list[str] = []
    downs: list[str] = []

    if not score_df.empty:
        top_priority = score_df[score_df["signal"] == "Prioritize"].sort_values("executive_score", ascending=False).head(2)
        for _, row in top_priority.iterrows():
            ups.append(
                f"{row['country_name']} stands out as a priority market, with strong opportunity conditions and evidence quality at {fmt_num(row['evidence_score'])}."
            )

        top_risk = score_df[score_df["signal"] == "Risk Watch"].sort_values("risk_score", ascending=False).head(2)
        for _, row in top_risk.iterrows():
            downs.append(
                f"{row['country_name']} sits on risk watch, with macro pressure high enough to justify closer downside monitoring."
            )

        weak_evidence = score_df[score_df["signal"] == "Validate First"].sort_values("evidence_score", ascending=True).head(1)
        for _, row in weak_evidence.iterrows():
            downs.append(
                f"{row['country_name']} needs validation before any strong call, because the evidence base is thinner than the rest of the portfolio."
            )

    if annual_df.empty:
        return ups[:3], downs[:3]

    trend_df = annual_df[annual_df["canonical_code"].isin(["GDP_GROWTH_ANNUAL", "INFLATION_CPI_ANNUAL", "UNEMPLOYMENT_RATE"])].copy()
    trend_df = trend_df.dropna(subset=["value"]).sort_values(["iso3", "canonical_code", "year"])
    latest_two = trend_df.groupby(["iso3", "country_name", "canonical_code", "canonical_name"]).tail(2).copy()
    latest_two["lag_value"] = latest_two.groupby(["iso3", "canonical_code"])["value"].shift(1)
    latest_two["delta"] = latest_two["value"] - latest_two["lag_value"]
    latest_changes = latest_two.dropna(subset=["delta"]).copy()

    growth_risers = latest_changes[latest_changes["canonical_code"] == "GDP_GROWTH_ANNUAL"].sort_values("delta", ascending=False).head(1)
    for _, row in growth_risers.iterrows():
        ups.append(
            f"{row['country_name']} shows the strongest recent improvement in GDP growth, up {fmt_num(row['delta'])} points versus the prior year."
        )

    inflation_worseners = latest_changes[latest_changes["canonical_code"] == "INFLATION_CPI_ANNUAL"].sort_values("delta", ascending=False).head(1)
    for _, row in inflation_worseners.iterrows():
        downs.append(
            f"{row['country_name']} recorded the sharpest recent inflation deterioration, rising by {fmt_num(row['delta'])} points year over year."
        )

    unemployment_improvers = latest_changes[latest_changes["canonical_code"] == "UNEMPLOYMENT_RATE"].sort_values("delta", ascending=True).head(1)
    for _, row in unemployment_improvers.iterrows():
        ups.append(
            f"{row['country_name']} improved most on unemployment, with the rate down {fmt_num(abs(row['delta']))} points from the prior year."
        )

    return ups[:3], downs[:3]


def render_page_header(api_health: dict, score_df: pd.DataFrame) -> None:
    prioritize_count = int((score_df["signal"] == "Prioritize").sum()) if not score_df.empty else 0
    risk_count = int((score_df["signal"] == "Risk Watch").sum()) if not score_df.empty else 0
    st.title("Global Economic Intelligence System")
    st.caption(
        "Executive and economist-facing product console for market prioritization, macro surveillance, forecast monitoring, and reconciliation."
    )
    st.markdown(
        f"**Operating posture:** API `{api_health['status']}` | Database `{api_health['database']}` | "
        f"Priority markets `{prioritize_count}` | Risk watch markets `{risk_count}`"
    )


def render_executive_brief(score_df: pd.DataFrame, annual_df: pd.DataFrame, system_health: dict, discrepancy_df: pd.DataFrame) -> None:
    st.subheader("Executive Brief")
    if score_df.empty:
        st.info("No scorecard data available.")
        return

    top_priority = score_df[score_df["signal"] == "Prioritize"].sort_values("executive_score", ascending=False).head(1)
    top_risk = score_df[score_df["signal"] == "Risk Watch"].sort_values("risk_score", ascending=False).head(1)

    a, b, c, d = st.columns(4)
    a.metric("Priority Markets", int((score_df["signal"] == "Prioritize").sum()))
    b.metric("Risk Watch Markets", int((score_df["signal"] == "Risk Watch").sum()))
    c.metric("Validate First Markets", int((score_df["signal"] == "Validate First").sum()))
    d.metric("Pipeline Status", pipeline_status_label(system_health["latest_status"]))

    left, right = st.columns([1.25, 1])
    with left:
        st.markdown("##### Current Read")
        if not top_priority.empty:
            row = top_priority.iloc[0]
            st.write(
                f"**Priority call:** {row['country_name']} is the strongest near-term candidate for strategic attention, "
                f"combining an executive score of {fmt_num(row['executive_score'])} with evidence quality at {fmt_num(row['evidence_score'])}."
            )
        if not top_risk.empty:
            row = top_risk.iloc[0]
            st.write(
                f"**Risk call:** {row['country_name']} requires immediate macro watch, with a risk score of {fmt_num(row['risk_score'])} "
                f"and a management posture of downside stress testing."
            )
        st.write(
            f"**Operational call:** Latest pipeline status is `{system_health['latest_status'] or 'unknown'}` with "
            f"{system_health['audit_records']} audit records and {system_health['sources_seen']} active sources."
        )
    with right:
        watchlist = score_df[["country_name", "signal", "executive_score", "risk_score", "evidence_score"]].copy()
        st.dataframe(
            watchlist.head(6),
            use_container_width=True,
            hide_index=True,
            height=245,
            column_config={
                "country_name": st.column_config.TextColumn("Country"),
                "signal": st.column_config.TextColumn("Posture"),
                "executive_score": st.column_config.NumberColumn("Executive", format="%.1f"),
                "risk_score": st.column_config.NumberColumn("Risk", format="%.1f"),
                "evidence_score": st.column_config.NumberColumn("Evidence", format="%.1f"),
            },
        )

    ups, downs = build_plain_english_brief(score_df, annual_df)
    left, right = st.columns(2)
    with left:
        st.markdown("##### Tailwinds")
        if ups:
            for item in ups:
                st.write(f"- {item}")
        else:
            st.info("No major upside signals available.")
    with right:
        st.markdown("##### Headwinds")
        if downs:
            for item in downs:
                st.write(f"- {item}")
        else:
            st.info("No major downside signals available.")


def render_market_monitor(score_df: pd.DataFrame) -> None:
    st.subheader("Market Monitor")
    if score_df.empty:
        st.info("No market monitoring data available.")
        return

    left, right = st.columns([1.2, 1])
    with left:
        fig = px.scatter(
            score_df,
            x="risk_score",
            y="opportunity_score",
            color="signal",
            size="evidence_score",
            hover_name="country_name",
            hover_data=["region", "executive_score"],
            title="Macro Positioning Map",
        )
        fig.update_layout(height=520)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        ranking = score_df[["country_name", "region", "signal", "opportunity_score", "risk_score", "evidence_score", "management_note"]]
        st.dataframe(
            ranking,
            use_container_width=True,
            hide_index=True,
            height=520,
            column_config={
                "country_name": st.column_config.TextColumn("Country"),
                "region": st.column_config.TextColumn("Region"),
                "signal": st.column_config.TextColumn("Posture"),
                "opportunity_score": st.column_config.NumberColumn("Opportunity", format="%.1f"),
                "risk_score": st.column_config.NumberColumn("Risk", format="%.1f"),
                "evidence_score": st.column_config.NumberColumn("Evidence", format="%.1f"),
                "management_note": st.column_config.TextColumn("Interpretation", width="large"),
            },
        )


def build_benchmark_table(left_profile: dict, right_profile: dict) -> pd.DataFrame:
    left_df = pd.DataFrame(left_profile["latest_snapshot"])
    right_df = pd.DataFrame(right_profile["latest_snapshot"])
    if left_df.empty or right_df.empty:
        return pd.DataFrame()

    for frame in (left_df, right_df):
        frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
        frame["canonical_name"] = frame["canonical_name"].map(pretty_name)

    merged = (
        left_df[["canonical_code", "canonical_name", "value", "unit"]]
        .rename(columns={"value": left_profile["country_name"]})
        .merge(
            right_df[["canonical_code", "canonical_name", "value"]].rename(columns={"value": right_profile["country_name"]}),
            on=["canonical_code", "canonical_name"],
            how="outer",
        )
    )
    return merged.sort_values("canonical_name")


def render_economist_lab(countries: list[dict], latest_df: pd.DataFrame, annual_df: pd.DataFrame) -> None:
    st.subheader("Economist Lab")
    country_lookup = build_country_lookup(countries)
    code_options = [item["code"] for item in countries]

    top_row_left, top_row_right = st.columns(2)
    with top_row_left:
        left_code = st.selectbox("Country A", code_options, index=0, format_func=lambda code: country_lookup[code], key="econ_left")
    with top_row_right:
        default_index = 1 if len(code_options) > 1 else 0
        right_code = st.selectbox("Country B", code_options, index=default_index, format_func=lambda code: country_lookup[code], key="econ_right")

    left_profile = load_country_profile(left_code)
    right_profile = load_country_profile(right_code)
    benchmark = build_benchmark_table(left_profile, right_profile)

    compare_left, compare_right = st.columns([1.15, 1])
    with compare_left:
        st.markdown("##### Cross-Country Benchmark")
        if benchmark.empty:
            st.info("No comparable benchmark rows available.")
        else:
            benchmark_display = benchmark.copy()
            for column in [left_profile["country_name"], right_profile["country_name"]]:
                if column in benchmark_display.columns:
                    benchmark_display[column] = pd.to_numeric(benchmark_display[column], errors="coerce")
            st.dataframe(
                benchmark_display,
                use_container_width=True,
                hide_index=True,
                height=320,
                column_config={
                    "canonical_name": st.column_config.TextColumn("Indicator", width="medium"),
                    "unit": st.column_config.TextColumn("Unit", width="small"),
                    left_profile["country_name"]: st.column_config.NumberColumn(left_profile["country_name"], format="%.2f"),
                    right_profile["country_name"]: st.column_config.NumberColumn(right_profile["country_name"], format="%.2f"),
                },
            )
    with compare_right:
        if not benchmark.empty:
            chart_df = benchmark[benchmark["canonical_code"].isin(KEY_INDICATORS[:5])].copy()
            chart_df = chart_df.melt(
                id_vars=["canonical_name"],
                value_vars=[left_profile["country_name"], right_profile["country_name"]],
                var_name="country_name",
                value_name="value",
            )
            fig = px.bar(
                chart_df,
                x="canonical_name",
                y="value",
                color="country_name",
                barmode="group",
                title="Latest Macro Snapshot",
            )
            fig.update_layout(height=320, xaxis_title="", yaxis_title="")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("##### Indicator Relationship Matrix")
    analysis_code = st.selectbox(
        "Correlation analysis country",
        code_options,
        index=code_options.index(left_code),
        format_func=lambda code: country_lookup[code],
        key="corr_country",
    )
    econ_df = annual_df[(annual_df["iso3"] == analysis_code) & (annual_df["canonical_code"].isin(KEY_INDICATORS))].copy()
    if econ_df.empty:
        st.info("Not enough annual series data to build a correlation matrix.")
        return

    econ_df["label"] = econ_df["canonical_name"].map(pretty_name)
    matrix_df = econ_df.pivot_table(index="year", columns="label", values="value", aggfunc="mean").sort_index()
    matrix_df = matrix_df.dropna(axis=1, how="all")
    if matrix_df.shape[0] < 3 or matrix_df.shape[1] < 2:
        st.info("Not enough overlapping data points to compute indicator correlations.")
        return

    corr = matrix_df.corr().round(2)
    heatmap = px.imshow(
        corr,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title=f"Indicator Correlation Matrix: {country_lookup[analysis_code]}",
    )
    heatmap.update_layout(height=560, xaxis_title="", yaxis_title="")
    st.plotly_chart(heatmap, use_container_width=True)

    focus_indicator = st.selectbox("Focus indicator", list(corr.columns), key="focus_indicator")
    related = corr[focus_indicator].drop(index=focus_indicator).sort_values(ascending=False).reset_index()
    related.columns = ["related_indicator", "correlation"]
    st.dataframe(
        related,
        use_container_width=True,
        hide_index=True,
        height=220,
        column_config={
            "related_indicator": st.column_config.TextColumn("Related Indicator"),
            "correlation": st.column_config.NumberColumn("Correlation", format="%.2f"),
        },
    )


def render_forecast_studio(countries: list[dict], indicators: list[dict], annual_df: pd.DataFrame) -> None:
    st.subheader("Forecast Studio")
    country_lookup = build_country_lookup(countries)
    indicator_lookup = {item["code"]: pretty_name(item["name"]) for item in indicators}
    indicator_options = [code for code in indicator_lookup if code in KEY_INDICATORS[:6]]
    code_options = [item["code"] for item in countries]

    c1, c2, c3 = st.columns(3)
    with c1:
        country_code = st.selectbox("Forecast country", code_options, format_func=lambda code: country_lookup[code], key="forecast_country")
    with c2:
        indicator_code = st.selectbox("Forecast indicator", indicator_options, format_func=lambda code: indicator_lookup[code], key="forecast_indicator")
    with c3:
        horizon = st.selectbox("Horizon (months)", [12, 24, 36, 48, 60], index=2)

    if st.button("Run Forecast"):
        try:
            result = api_post(
                "/forecast/run",
                {
                    "country_code": country_code,
                    "indicator_code": indicator_code,
                    "horizon_months": horizon,
                },
            )
            st.session_state["last_forecast_result"] = result
            st.session_state["last_forecast_request"] = {
                "country_code": country_code,
                "indicator_code": indicator_code,
            }
        except HTTPError as exc:
            st.error(f"Forecast request failed: {exc}")

    result = st.session_state.get("last_forecast_result")
    request_meta = st.session_state.get("last_forecast_request")
    if not result or not request_meta:
        st.info("Run a forecast to extend the historical trend with a forward view.")
        return

    history_df = annual_df[
        (annual_df["iso3"] == request_meta["country_code"])
        & (annual_df["canonical_code"] == request_meta["indicator_code"])
    ][["year", "value"]].dropna().sort_values("year")

    pred_df = pd.DataFrame(result["predictions"])
    metric_df = pd.DataFrame(result["metrics"])
    pred_df = pred_df[pred_df["model_name"] == result["selected_model"]].copy()
    pred_df["forecast_value"] = pd.to_numeric(pred_df["forecast_value"], errors="coerce")
    pred_df = pred_df.sort_values("forecast_year")

    rmse = None
    if not metric_df.empty:
        selected_metrics = metric_df[metric_df["model_name"] == result["selected_model"]]
        if not selected_metrics.empty:
            rmse = pd.to_numeric(selected_metrics["rmse"], errors="coerce").iloc[0]

    chart = go.Figure()
    if not history_df.empty:
        chart.add_trace(
            go.Scatter(
                x=history_df["year"],
                y=history_df["value"],
                mode="lines+markers",
                name="History",
                line={"shape": "spline", "width": 3, "color": "#1f4e79"},
            )
        )
    if not pred_df.empty:
        if rmse is not None and pd.notna(rmse):
            pred_df["upper"] = pred_df["forecast_value"] + rmse
            pred_df["lower"] = pred_df["forecast_value"] - rmse
            chart.add_trace(
                go.Scatter(
                    x=pred_df["forecast_year"],
                    y=pred_df["upper"],
                    mode="lines",
                    line={"width": 0},
                    showlegend=False,
                    hoverinfo="skip",
                )
            )
            chart.add_trace(
                go.Scatter(
                    x=pred_df["forecast_year"],
                    y=pred_df["lower"],
                    mode="lines",
                    line={"width": 0},
                    fill="tonexty",
                    fillcolor="rgba(198, 40, 40, 0.15)",
                    name="RMSE band",
                    hoverinfo="skip",
                )
            )
        chart.add_trace(
            go.Scatter(
                x=pred_df["forecast_year"],
                y=pred_df["forecast_value"],
                mode="lines+markers",
                name=f"Forecast ({result['selected_model']})",
                line={"shape": "spline", "width": 3, "dash": "dash", "color": "#c62828"},
            )
        )

    chart.update_layout(
        title=f"{country_lookup[request_meta['country_code']]}: {indicator_lookup[request_meta['indicator_code']]}",
        height=520,
        xaxis_title="Year",
        yaxis_title="Value",
    )
    st.plotly_chart(chart, use_container_width=True)

    left, right = st.columns([1.1, 1])
    with left:
        st.markdown(
            f"Selected model: `{result['selected_model']}` | Run ID: `{result['run_id']}`"
        )
        if not history_df.empty and not pred_df.empty:
            delta = pred_df["forecast_value"].iloc[-1] - history_df["value"].iloc[-1]
            st.write(
                f"Forecast extension suggests a move of {fmt_num(delta)} from the latest actual reading over the selected horizon."
            )
    with right:
        st.dataframe(
            metric_df,
            use_container_width=True,
            hide_index=True,
            height=220,
            column_config={
                "model_name": st.column_config.TextColumn("Model"),
                "mae": st.column_config.NumberColumn("MAE", format="%.2f"),
                "rmse": st.column_config.NumberColumn("RMSE", format="%.2f"),
                "mape": st.column_config.NumberColumn("MAPE", format="%.2f"),
                "smape": st.column_config.NumberColumn("sMAPE", format="%.2f"),
            },
        )


def render_data_trust_hub(api_health: dict, system_health: dict, discrepancy_df: pd.DataFrame) -> None:
    st.subheader("Data Trust Hub")
    a, b, c, d = st.columns(4)
    a.metric("API Status", api_health["status"])
    b.metric("Database", api_health["database"])
    c.metric("Latest Source", system_health["latest_source"] or "-")
    d.metric("Latest Stage", system_health["latest_stage"] or "-")
    st.markdown("##### Warehouse Assurance")
    st.write(
        f"The warehouse currently shows `{system_health['audit_records']}` audit records across "
        f"`{system_health['sources_seen']}` active sources. Use this hub to inspect source alignment, "
        "pipeline stability, and audit evidence before trusting downstream analysis."
    )

    left, right = st.columns([1.15, 1])
    with left:
        st.markdown("##### Source Discrepancy Review")
        if discrepancy_df.empty:
            st.info("No discrepancy data available.")
        else:
            recon = discrepancy_df.copy()
            recon["indicator"] = recon["canonical_name"].map(pretty_name)
            recon = recon.sort_values("absolute_difference", ascending=False)
            st.dataframe(
                recon[["country_name", "indicator", "year", "absolute_difference", "unit"]],
                use_container_width=True,
                hide_index=True,
                height=420,
                column_config={
                    "country_name": st.column_config.TextColumn("Country"),
                    "indicator": st.column_config.TextColumn("Indicator", width="medium"),
                    "year": st.column_config.NumberColumn("Year", format="%d"),
                    "absolute_difference": st.column_config.NumberColumn("Abs Diff", format="%.2f"),
                    "unit": st.column_config.TextColumn("Unit"),
                },
            )
    with right:
        recent_audits = pd.DataFrame(system_health["recent_audits"])
        st.markdown("##### Audit Trail")
        if recent_audits.empty:
            st.info("No audit trail available.")
        else:
            st.dataframe(
                recent_audits,
                use_container_width=True,
                hide_index=True,
                height=420,
                column_config={
                    "run_ts": st.column_config.DatetimeColumn("Run Time"),
                    "source_name": st.column_config.TextColumn("Source"),
                    "pipeline_stage": st.column_config.TextColumn("Stage"),
                    "status": st.column_config.TextColumn("Status"),
                    "rows_loaded": st.column_config.NumberColumn("Loaded", format="%d"),
                    "rows_rejected": st.column_config.NumberColumn("Rejected", format="%d"),
                    "duration_seconds": st.column_config.NumberColumn("Duration", format="%.1f s"),
                },
            )


def main() -> None:
    try:
        api_health = load_health()
        system_health = load_system_health()
        countries = load_countries()
        indicators = load_indicators()
        latest_df = load_latest_snapshot()
        annual_df = load_annual_snapshot()
        discrepancy_df = load_discrepancy()
    except Exception as exc:
        st.error(str(exc))
        st.stop()

    score_df = build_scorecard(latest_df)
    render_page_header(api_health, score_df)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Executive Brief", "Market Monitor", "Economist Lab", "Forecast Studio", "Data Trust Hub"]
    )
    with tab1:
        render_executive_brief(score_df, annual_df, system_health, discrepancy_df)
    with tab2:
        render_market_monitor(score_df)
    with tab3:
        render_economist_lab(countries, latest_df, annual_df)
    with tab4:
        render_forecast_studio(countries, indicators, annual_df)
    with tab5:
        render_data_trust_hub(api_health, system_health, discrepancy_df)


if __name__ == "__main__":
    main()
