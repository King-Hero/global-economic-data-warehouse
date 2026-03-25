from __future__ import annotations

import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


load_dotenv()

st.set_page_config(
    page_title="GEDW Dashboard",
    page_icon="🌍",
    layout="wide",
)


def get_engine():
    url = (
        f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}"
        f"/{os.getenv('POSTGRES_DB')}"
    )
    return create_engine(url, pool_pre_ping=True)


@st.cache_resource
def get_cached_engine():
    return get_engine()


@st.cache_data(ttl=3600)
def get_indicator_options() -> pd.DataFrame:
    engine = get_cached_engine()
    query = """
        SELECT DISTINCT canonical_name
        FROM warehouse.dim_indicator
        ORDER BY canonical_name;
    """
    return pd.read_sql(query, engine)


@st.cache_data(ttl=3600)
def get_country_options() -> pd.DataFrame:
    engine = get_cached_engine()
    query = """
        SELECT DISTINCT iso3, country_name
        FROM warehouse.dim_country
        ORDER BY country_name;
    """
    return pd.read_sql(query, engine)


@st.cache_data(ttl=3600)
def get_country_overview_data(
    countries: tuple[str, ...],
    indicator_name: str,
    source_name: str,
) -> pd.DataFrame:
    engine = get_cached_engine()
    query = text(
        """
        SELECT
            iso3,
            country_name,
            canonical_name,
            source_name,
            year,
            value,
            unit,
            is_estimate
        FROM marts.mart_annual_snapshot
        WHERE canonical_name = :indicator_name
          AND source_name = :source_name
          AND iso3 = ANY(:countries)
          AND value IS NOT NULL
        ORDER BY country_name, year;
        """
    )
    return pd.read_sql(
        query,
        engine,
        params={
            "indicator_name": indicator_name,
            "source_name": source_name,
            "countries": list(countries),
        },
    )


@st.cache_data(ttl=3600)
def get_discrepancy_data() -> pd.DataFrame:
    engine = get_cached_engine()
    query = """
        SELECT
            country_name,
            iso3,
            canonical_name,
            year,
            world_bank_value,
            imf_value,
            absolute_difference,
            unit
        FROM marts.mart_source_discrepancy
        ORDER BY absolute_difference DESC;
    """
    return pd.read_sql(query, engine)


@st.cache_data(ttl=3600)
def get_fred_monthly_indicator_options() -> pd.DataFrame:
    engine = get_cached_engine()
    query = """
        SELECT DISTINCT canonical_name, canonical_code
        FROM marts.mart_fred_monthly
        ORDER BY canonical_name;
    """
    return pd.read_sql(query, engine)


@st.cache_data(ttl=3600)
def get_fred_monthly_data(
    canonical_codes: tuple[str, ...],
    year_min: int,
    year_max: int,
) -> pd.DataFrame:
    engine = get_cached_engine()
    query = text(
        """
        SELECT
            canonical_code,
            canonical_name,
            category,
            unit,
            year,
            month,
            full_date,
            value,
            period_label
        FROM marts.mart_fred_monthly
        WHERE canonical_code = ANY(:codes)
          AND year BETWEEN :year_min AND :year_max
          AND value IS NOT NULL
        ORDER BY full_date;
        """
    )
    return pd.read_sql(
        query,
        engine,
        params={
            "codes": list(canonical_codes),
            "year_min": year_min,
            "year_max": year_max,
        },
    )


@st.cache_data(ttl=3600)
def get_audit_data() -> pd.DataFrame:
    engine = get_cached_engine()
    query = """
        SELECT
            a.run_ts,
            s.source_name,
            a.pipeline_stage,
            a.rows_fetched,
            a.rows_loaded,
            a.rows_rejected,
            a.status,
            a.duration_seconds
        FROM warehouse.fact_ingestion_audit a
        LEFT JOIN warehouse.dim_source s
          ON a.source_key = s.source_key
        ORDER BY a.run_ts DESC;
    """
    return pd.read_sql(query, engine)


def render_country_overview():
    st.title("Country Macro Overview")

    countries_df = get_country_options()
    indicators_df = get_indicator_options()

    country_map = dict(zip(countries_df["country_name"], countries_df["iso3"]))
    country_names = countries_df["country_name"].tolist()
    indicator_names = indicators_df["canonical_name"].tolist()

    selected_country_names = st.multiselect(
        "Choose countries",
        options=country_names,
        default=country_names,
    )

    selected_indicator = st.selectbox(
        "Choose indicator",
        options=indicator_names,
        index=0 if indicator_names else None,
    )

    selected_source = st.selectbox(
        "Choose source",
        options=["world_bank", "imf", "fred"],
        index=0,
    )

    if not selected_country_names:
        st.warning("Select at least one country.")
        return

    selected_countries = tuple(country_map[name] for name in selected_country_names)
    df = get_country_overview_data(selected_countries, selected_indicator, selected_source)

    if df.empty:
        st.warning("No data found for the selected filters.")
        return

    st.subheader("Latest values")
    latest_df = (
        df.sort_values(["country_name", "year"])
        .groupby("country_name", as_index=False)
        .tail(1)
        .sort_values("country_name")
    )

    cols = st.columns(min(len(latest_df), 4))
    for i, (_, row) in enumerate(latest_df.iterrows()):
        cols[i % len(cols)].metric(
            label=row["country_name"],
            value=f"{row['value']:.2f}" if pd.notnull(row["value"]) else "NULL",
            delta=f"{row['year']}",
        )

    fig = px.line(
        df,
        x="year",
        y="value",
        color="country_name",
        markers=True,
        title=f"{selected_indicator} — {selected_source}",
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Raw values")
    st.dataframe(
        df[["country_name", "year", "value", "unit", "source_name", "is_estimate"]],
        use_container_width=True,
    )


def render_discrepancy_explorer():
    st.title("Where World Bank and IMF Disagree")
    st.write(
        "This view highlights rows where World Bank and IMF report different values "
        "for the same country, indicator, and year. This is useful for source reconciliation "
        "and understanding definitional or timing differences."
    )

    df = get_discrepancy_data()

    if df.empty:
        st.warning("No discrepancies found.")
        return

    top15 = df.head(15).copy()

    fig = px.bar(
        top15,
        x="absolute_difference",
        y="country_name",
        color="canonical_name",
        orientation="h",
        title="Top 15 source discrepancies",
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)

    largest = df.iloc[0]
    st.info(
        f"Largest discrepancy: {largest['country_name']} | {largest['canonical_name']} | "
        f"{largest['year']} | WB={largest['world_bank_value']} | IMF={largest['imf_value']} | "
        f"Diff={largest['absolute_difference']}"
    )

    country_filter = st.selectbox(
        "Filter by country",
        options=["All"] + sorted(df["country_name"].dropna().unique().tolist()),
    )
    indicator_filter = st.selectbox(
        "Filter by indicator",
        options=["All"] + sorted(df["canonical_name"].dropna().unique().tolist()),
    )

    filtered = df.copy()
    if country_filter != "All":
        filtered = filtered[filtered["country_name"] == country_filter]
    if indicator_filter != "All":
        filtered = filtered[filtered["canonical_name"] == indicator_filter]

    st.subheader("Discrepancy table")
    st.dataframe(filtered, use_container_width=True)


def render_us_macro_signals():
    st.title("US Macro Signals")

    options_df = get_fred_monthly_indicator_options()
    if options_df.empty:
        st.warning("No FRED monthly data found.")
        return

    name_to_code = dict(zip(options_df["canonical_name"], options_df["canonical_code"]))
    names = options_df["canonical_name"].tolist()

    selected_names = st.multiselect(
        "Choose FRED indicators",
        options=names,
        default=names[:2] if len(names) >= 2 else names,
    )

    if not selected_names:
        st.warning("Select at least one indicator.")
        return

    year_range = st.slider(
        "Year range",
        min_value=1995,
        max_value=2026,
        value=(2018, 2026),
    )

    selected_codes = tuple(name_to_code[name] for name in selected_names)
    df = get_fred_monthly_data(selected_codes, year_range[0], year_range[1])

    if df.empty:
        st.warning("No data found for selected indicators and date range.")
        return

    plot_df = df.copy()
    if len(selected_codes) > 1:
        plot_df = plot_df.sort_values(["canonical_code", "full_date"])
        plot_df["value_indexed"] = (
            plot_df.groupby("canonical_code")["value"]
            .transform(lambda s: (s / s.iloc[0]) * 100 if len(s) > 0 and s.iloc[0] != 0 else s)
        )
        y_col = "value_indexed"
        y_title = "Index = 100"
    else:
        y_col = "value"
        y_title = "Value"

    fig = px.line(
        plot_df,
        x="full_date",
        y=y_col,
        color="canonical_name",
        title="US Macro Signals",
    )
    fig.update_yaxes(title=y_title)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Raw data")
    st.dataframe(
        df[["canonical_name", "full_date", "value", "period_label", "unit"]],
        use_container_width=True,
    )


def render_pipeline_audit():
    st.title("Pipeline Health")

    df = get_audit_data()
    if df.empty:
        st.warning("No audit records found.")
        return

    def color_status(val):
        if val == "SUCCESS":
            return "background-color: #d1fae5; color: #065f46;"
        if val == "PARTIAL":
            return "background-color: #fef3c7; color: #92400e;"
        if val == "FAILED":
            return "background-color: #fee2e2; color: #991b1b;"
        return ""

    st.subheader("Audit trail")
    styled = df.style.applymap(color_status, subset=["status"])
    st.dataframe(styled, use_container_width=True)

    chart_df = (
        df.groupby(["source_name", "pipeline_stage"], dropna=False, as_index=False)["rows_loaded"]
        .sum()
        .fillna({"rows_loaded": 0})
    )

    fig = px.bar(
        chart_df,
        x="source_name",
        y="rows_loaded",
        color="pipeline_stage",
        barmode="group",
        title="Rows loaded per source per pipeline stage",
    )
    st.plotly_chart(fig, use_container_width=True)


def main():
    st.sidebar.title("GEDW Navigation")
    page = st.sidebar.selectbox(
        "Choose page",
        [
            "Country Macro Overview",
            "Source Discrepancy Explorer",
            "US Macro Signals",
            "Pipeline Health",
        ],
    )

    if page == "Country Macro Overview":
        render_country_overview()
    elif page == "Source Discrepancy Explorer":
        render_discrepancy_explorer()
    elif page == "US Macro Signals":
        render_us_macro_signals()
    elif page == "Pipeline Health":
        render_pipeline_audit()


if __name__ == "__main__":
    main()
