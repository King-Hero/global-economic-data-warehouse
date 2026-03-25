-- ============================================================
-- Query 1 — GDP growth by country, latest 5 available years
-- Shows annual GDP growth across countries for the latest 5 years
-- available in the warehouse. Uses only joins through dimensions.
-- ============================================================
WITH latest_year AS (
    SELECT MAX(d.year) AS max_year
    FROM warehouse.fact_macro_observation f
    JOIN warehouse.dim_date d
      ON f.date_key = d.date_key
    WHERE f.value IS NOT NULL
)
SELECT
    c.country_name,
    d.year,
    f.value AS gdp_growth_pct,
    f.is_estimate
FROM warehouse.fact_macro_observation f
JOIN warehouse.dim_country   c ON f.country_key   = c.country_key
JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
CROSS JOIN latest_year ly
WHERE i.canonical_code = 'GDP_GROWTH_ANNUAL'
  AND d.year >= ly.max_year - 4
  AND f.value IS NOT NULL
ORDER BY d.year DESC, f.value DESC;


-- ============================================================
-- Query 2 — Latest available value per country per indicator
-- Returns the most recent non-null value for every indicator for
-- every country and source.
-- ============================================================
SELECT
    c.country_name,
    i.canonical_name,
    d.year,
    f.value,
    i.unit,
    s.source_name,
    f.is_estimate
FROM warehouse.fact_macro_observation f
JOIN warehouse.dim_country   c ON f.country_key   = c.country_key
JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
JOIN warehouse.dim_source    s ON f.source_key    = s.source_key
JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
WHERE (f.country_key, f.indicator_key, f.source_key, d.year) IN (
    SELECT
        ff.country_key,
        ff.indicator_key,
        ff.source_key,
        MAX(dd.year)
    FROM warehouse.fact_macro_observation ff
    JOIN warehouse.dim_date dd
      ON ff.date_key = dd.date_key
    WHERE ff.value IS NOT NULL
    GROUP BY ff.country_key, ff.indicator_key, ff.source_key
)
ORDER BY c.country_name, i.canonical_name;


-- ============================================================
-- Query 3 — Jamaica macro snapshot
-- Full macro profile for Jamaica across all available indicators.
-- ============================================================
SELECT
    i.canonical_name,
    i.category,
    d.year,
    f.value,
    i.unit,
    f.is_estimate
FROM warehouse.fact_macro_observation f
JOIN warehouse.dim_country   c ON f.country_key   = c.country_key
JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
WHERE c.iso3 = 'JAM'
  AND f.value IS NOT NULL
ORDER BY i.canonical_name, d.year DESC;


-- ============================================================
-- Query 4 — Pipeline audit trail
-- Full audit history of every pipeline run.
-- ============================================================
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
    a.duration_seconds,
    a.error_message
FROM warehouse.fact_ingestion_audit a
LEFT JOIN warehouse.dim_source s
  ON a.source_key = s.source_key
ORDER BY a.run_ts DESC;


-- ============================================================
-- Query 5 — Cross-country inflation comparison, 2015 to latest
-- Inflation comparison across all 7 countries from 2015 onward.
-- ============================================================
SELECT
    c.country_name,
    d.year,
    f.value AS inflation_pct
FROM warehouse.fact_macro_observation f
JOIN warehouse.dim_country   c ON f.country_key   = c.country_key
JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
WHERE i.canonical_code = 'INFLATION_CPI_ANNUAL'
  AND d.year >= 2015
  AND f.value IS NOT NULL
ORDER BY d.year DESC, c.country_name;

-- ============================================================
-- Query 6 — Source discrepancy: where do WB and IMF disagree?
-- ============================================================
SELECT
    country_name,
    canonical_name,
    year,
    world_bank_value,
    imf_value,
    absolute_difference,
    unit
FROM marts.mart_source_discrepancy
WHERE year >= 2015
ORDER BY absolute_difference DESC
LIMIT 20;

-- ============================================================
-- Query 7 — US yield curve: monthly spread 2018 to present
-- ============================================================
SELECT
    year,
    month,
    full_date,
    value AS yield_spread_pct
FROM marts.mart_fred_monthly
WHERE canonical_code = 'YIELD_SPREAD_10Y2Y'
  AND year >= 2018
ORDER BY full_date;

-- ============================================================
-- Query 8 — Annual snapshot: GDP growth comparison WB vs IMF
-- ============================================================
SELECT
    country_name,
    year,
    source_name,
    value AS gdp_growth_pct,
    is_estimate
FROM marts.mart_annual_snapshot
WHERE canonical_code = 'GDP_GROWTH_ANNUAL'
  AND year >= 2018
ORDER BY country_name, year, source_name;

-- ============================================================
-- Query 9 — Jamaica full profile, latest values only
-- ============================================================
SELECT
    canonical_name,
    category,
    source_name,
    year,
    value,
    unit,
    is_estimate
FROM marts.mart_latest_by_country
WHERE iso3 = 'JAM'
ORDER BY category, canonical_name, source_name;