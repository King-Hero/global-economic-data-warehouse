from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# -----------------------------
# Page setup
# -----------------------------
st.set_page_config(
    page_title="Global Economic Intelligence Console",
    layout="wide",
)

# -----------------------------
# Paths
# -----------------------------
PROJECT_ROOT = Path(__file__).resolve().parent
PAGE1_PATH = PROJECT_ROOT / "data" / "presentation" / "page_1_executive_overview.csv"

# -----------------------------
# Data loading
# -----------------------------
@st.cache_data
def load_page_1_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Could not find Page 1 dataset at: {path}")
    return pd.read_csv(path)


df = load_page_1_data(PAGE1_PATH)

# -----------------------------
# Basic styling
# -----------------------------
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1rem;
        color: #9aa0a6;
        margin-bottom: 1.2rem;
    }
    .section-title {
        font-size: 1.2rem;
        font-weight: 600;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
    }
    .insight-box {
        padding: 1rem;
        border-radius: 0.75rem;
        background-color: rgba(120, 120, 120, 0.08);
        border: 1px solid rgba(120, 120, 120, 0.2);
        margin-top: 0.5rem;
        margin-bottom: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------
# Helpers
# -----------------------------
def fmt_num(value, decimals=2):
    if pd.isna(value):
        return "N/A"
    return f"{value:.{decimals}f}"


def get_top_row(data: pd.DataFrame, flag_col: str) -> pd.Series:
    result = data[data[flag_col] == True]
    if result.empty:
        return pd.Series(dtype="object")
    return result.iloc[0]


def get_dominant_regime(data: pd.DataFrame) -> tuple[str, int]:
    counts = data["macro_regime"].value_counts(dropna=False)
    if counts.empty:
        return "N/A", 0
    return counts.index[0], int(counts.iloc[0])


def build_narrative(data: pd.DataFrame) -> str:
    top_opportunity = get_top_row(data, "is_top_opportunity")
    lowest_risk = get_top_row(data, "is_lowest_risk")
    strongest_labor = get_top_row(data, "is_strongest_labor")
    highest_inflation = get_top_row(data, "is_highest_inflation_pressure")
    dominant_regime, regime_count = get_dominant_regime(data)

    parts = []

    if not top_opportunity.empty:
        parts.append(
            f"{top_opportunity['country_name']} currently ranks as the top opportunity economy, "
            f"with an opportunity score of {fmt_num(top_opportunity['macro_opportunity_score'])}."
        )

    if not lowest_risk.empty:
        parts.append(
            f"{lowest_risk['country_name']} appears to be the lowest-risk economy in the current tracked set, "
            f"with a macro risk score of {fmt_num(lowest_risk['macro_risk_score'])}."
        )

    if not strongest_labor.empty:
        parts.append(
            f"{strongest_labor['country_name']} has the strongest labor market profile, "
            f"supported by an unemployment rate of {fmt_num(strongest_labor['unemployment'])}% "
            f"in {int(strongest_labor['labor_year']) if not pd.isna(strongest_labor['labor_year']) else 'N/A'}."
        )

    if not highest_inflation.empty:
        parts.append(
            f"{highest_inflation['country_name']} remains the highest inflation-pressure market, "
            f"with an inflation pressure score of {fmt_num(highest_inflation['inflation_pressure_score'])}."
        )

    parts.append(
        f"The current country set is dominated by the {dominant_regime} regime "
        f"({regime_count} country{'ies' if regime_count != 1 else ''})."
    )

    return " ".join(parts)


def plot_rank_bar(data: pd.DataFrame, metric_col: str, title: str, ascending: bool):
    plot_df = data[["country_name", metric_col]].dropna().sort_values(metric_col, ascending=ascending)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(plot_df["country_name"], plot_df[metric_col])
    ax.set_title(title)
    ax.set_xlabel(metric_col.replace("_", " ").title())
    ax.set_ylabel("")
    plt.tight_layout()
    st.pyplot(fig)


def plot_regime_distribution(data: pd.DataFrame):
    regime_counts = (
        data["macro_regime"]
        .fillna("Unknown")
        .value_counts()
        .reset_index()
    )
    regime_counts.columns = ["macro_regime", "count"]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(regime_counts["macro_regime"], regime_counts["count"])
    ax.set_title("Macro Regime Distribution")
    ax.set_xlabel("")
    ax.set_ylabel("Country Count")
    plt.xticks(rotation=20)
    plt.tight_layout()
    st.pyplot(fig)


# -----------------------------
# Sidebar filters
# -----------------------------
st.sidebar.header("Filters")

region_options = ["All"] + sorted(df["region"].dropna().unique().tolist())
income_options = ["All"] + sorted(df["income_group"].dropna().unique().tolist())
regime_options = ["All"] + sorted(df["macro_regime"].dropna().unique().tolist())

selected_region = st.sidebar.selectbox("Region", region_options)
selected_income = st.sidebar.selectbox("Income Group", income_options)
selected_regime = st.sidebar.selectbox("Macro Regime", regime_options)

filtered_df = df.copy()

if selected_region != "All":
    filtered_df = filtered_df[filtered_df["region"] == selected_region]

if selected_income != "All":
    filtered_df = filtered_df[filtered_df["income_group"] == selected_income]

if selected_regime != "All":
    filtered_df = filtered_df[filtered_df["macro_regime"] == selected_regime]

# -----------------------------
# Empty state
# -----------------------------
if filtered_df.empty:
    st.markdown('<div class="main-title">Global Economic Intelligence Console</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-title">No countries match the current filter selection.</div>',
        unsafe_allow_html=True,
    )
    st.stop()

# -----------------------------
# Header
# -----------------------------
st.markdown('<div class="main-title">Global Economic Intelligence Console</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Executive Overview — macro opportunity, risk, regime, and momentum across tracked economies.</div>',
    unsafe_allow_html=True,
)

col_a, col_b, col_c = st.columns(3)
with col_a:
    st.caption(f"Tracked countries: {filtered_df['country_name'].nunique()}")
with col_b:
    st.caption("Active source base: World Bank")
with col_c:
    st.caption("Page: Executive Overview")

# -----------------------------
# KPI cards
# -----------------------------
top_opportunity = get_top_row(filtered_df, "is_top_opportunity")
lowest_risk = get_top_row(filtered_df, "is_lowest_risk")
strongest_labor = get_top_row(filtered_df, "is_strongest_labor")
highest_inflation = get_top_row(filtered_df, "is_highest_inflation_pressure")
dominant_regime, dominant_regime_count = get_dominant_regime(filtered_df)

k1, k2, k3, k4, k5 = st.columns(5)

with k1:
    st.metric(
        "Top Opportunity",
        top_opportunity["country_name"] if not top_opportunity.empty else "N/A",
        fmt_num(top_opportunity["macro_opportunity_score"]) if not top_opportunity.empty else None,
    )

with k2:
    st.metric(
        "Lowest Risk",
        lowest_risk["country_name"] if not lowest_risk.empty else "N/A",
        fmt_num(lowest_risk["macro_risk_score"]) if not lowest_risk.empty else None,
    )

with k3:
    st.metric(
        "Strongest Labor",
        strongest_labor["country_name"] if not strongest_labor.empty else "N/A",
        fmt_num(strongest_labor["labor_market_score"]) if not strongest_labor.empty else None,
    )

with k4:
    st.metric(
        "Highest Inflation Pressure",
        highest_inflation["country_name"] if not highest_inflation.empty else "N/A",
        fmt_num(highest_inflation["inflation_pressure_score"]) if not highest_inflation.empty else None,
    )

with k5:
    st.metric(
        "Dominant Regime",
        dominant_regime,
        dominant_regime_count,
    )

# -----------------------------
# Main visuals
# -----------------------------
st.markdown('<div class="section-title">Macro Rankings</div>', unsafe_allow_html=True)

v1, v2, v3 = st.columns([1.2, 1.2, 1])

with v1:
    plot_rank_bar(
        filtered_df,
        metric_col="macro_opportunity_score",
        title="Opportunity Ranking",
        ascending=True,
    )

with v2:
    plot_rank_bar(
        filtered_df,
        metric_col="macro_risk_score",
        title="Risk Ranking",
        ascending=False,
    )

with v3:
    plot_regime_distribution(filtered_df)

# -----------------------------
# Countries to watch + momentum
# -----------------------------
left, right = st.columns([1.2, 1])

with left:
    st.markdown('<div class="section-title">Countries to Watch</div>', unsafe_allow_html=True)

    watch_cols = [
        "country_name",
        "macro_opportunity_score",
        "macro_risk_score",
        "macro_regime",
        "macro_momentum_regime",
        "country_watch_flag",
    ]

    watch_df = filtered_df[filtered_df["country_watch_flag"] == True][watch_cols].copy()

    if watch_df.empty:
        st.info("No countries are currently flagged under the watch logic.")
    else:
        st.dataframe(watch_df, use_container_width=True)

with right:
    st.markdown('<div class="section-title">Momentum Signal Matrix</div>', unsafe_allow_html=True)

    signal_cols = [
        "country_name",
        "growth_signal",
        "inflation_signal",
        "labor_signal",
        "macro_momentum_regime",
    ]

    signal_df = filtered_df[signal_cols].copy()
    st.dataframe(signal_df, use_container_width=True)

# -----------------------------
# Narrative box
# -----------------------------
st.markdown('<div class="section-title">Executive Insight</div>', unsafe_allow_html=True)

narrative = build_narrative(filtered_df)

st.markdown(
    f'<div class="insight-box">{narrative}</div>',
    unsafe_allow_html=True,
)

# -----------------------------
# Optional full table
# -----------------------------
with st.expander("Show Executive Overview Dataset"):
    st.dataframe(filtered_df, use_container_width=True)
