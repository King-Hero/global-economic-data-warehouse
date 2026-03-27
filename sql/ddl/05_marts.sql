CREATE OR REPLACE VIEW marts.mart_latest_by_country AS
SELECT
    c.iso3,
    c.country_name,
    c.region,
    i.canonical_code,
    i.canonical_name,
    i.category,
    i.unit,
    i.higher_is_better,
    s.source_name,
    d.year,
    d.full_date,
    f.value,
    f.is_estimate,
    f.frequency
FROM warehouse.fact_macro_observation f
JOIN warehouse.dim_country   c ON f.country_key   = c.country_key
JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
JOIN warehouse.dim_source    s ON f.source_key    = s.source_key
JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
WHERE f.value IS NOT NULL
  AND (c.country_key, i.indicator_key, s.source_key, d.date_key) IN (
      SELECT country_key, indicator_key, source_key, MAX(date_key)
      FROM warehouse.fact_macro_observation
      WHERE value IS NOT NULL
      GROUP BY country_key, indicator_key, source_key
  );

CREATE OR REPLACE VIEW marts.mart_annual_snapshot AS
SELECT
    c.iso3,
    c.country_name,
    c.region,
    c.income_group,
    i.canonical_code,
    i.canonical_name,
    i.category,
    i.unit,
    i.higher_is_better,
    s.source_name,
    s.trust_tier,
    d.year,
    f.value,
    f.is_estimate,
    f.is_revised,
    f.load_ts,
    f.frequency
FROM warehouse.fact_macro_observation f
JOIN warehouse.dim_country   c ON f.country_key   = c.country_key
JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
JOIN warehouse.dim_source    s ON f.source_key    = s.source_key
JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
WHERE f.frequency = 'ANNUAL';

CREATE OR REPLACE VIEW marts.mart_fred_monthly AS
SELECT
    i.canonical_code,
    i.canonical_name,
    i.category,
    i.unit,
    d.year,
    d.month,
    d.full_date,
    f.value,
    f.period_label,
    f.frequency
FROM warehouse.fact_macro_observation f
JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
JOIN warehouse.dim_source    s ON f.source_key    = s.source_key
JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
WHERE s.source_name = 'fred'
  AND f.frequency = 'MONTHLY'
ORDER BY i.canonical_code, d.full_date;


--DROP VIEW marts.mart_source_discrepancy;
CREATE OR REPLACE VIEW marts.mart_source_discrepancy AS
WITH paired AS (
    SELECT
        c.country_name,
        c.iso3,
        i.canonical_name,
        i.canonical_code,
        d.year,
        NULLIF(wb.value::text, 'NaN')::numeric AS world_bank_value_clean,
        NULLIF(imf.value::text, 'NaN')::numeric AS imf_value_clean,
        i.unit
    FROM warehouse.fact_macro_observation wb
    JOIN warehouse.fact_macro_observation imf
        ON wb.country_key   = imf.country_key
       AND wb.indicator_key = imf.indicator_key
       AND wb.date_key      = imf.date_key
    JOIN warehouse.dim_country   c  ON wb.country_key   = c.country_key
    JOIN warehouse.dim_indicator i  ON wb.indicator_key = i.indicator_key
    JOIN warehouse.dim_date      d  ON wb.date_key      = d.date_key
    JOIN warehouse.dim_source    s1 ON wb.source_key    = s1.source_key
    JOIN warehouse.dim_source    s2 ON imf.source_key   = s2.source_key
    WHERE s1.source_name = 'world_bank'
      AND s2.source_name = 'imf'
      AND wb.value IS NOT NULL
      AND imf.value IS NOT NULL
	  AND wb.value::text = 'NaN'
      AND imf.value::text = 'NaN'
),
filtered AS (
    SELECT
        country_name,
        iso3,
        canonical_name,
        canonical_code,
        year,
        world_bank_value_clean,
        imf_value_clean,
        unit
    FROM paired
    WHERE world_bank_value_clean IS NOT NULL
      AND imf_value_clean IS NOT NULL
)
SELECT
    country_name,
    iso3,
    canonical_name,
    canonical_code,
    year,
    world_bank_value_clean AS world_bank_value,
    imf_value_clean AS imf_value,
    ROUND(ABS(world_bank_value_clean - imf_value_clean), 4) AS absolute_difference,
    unit
FROM filtered;