
  create view "gedw"."marts_marts"."mart_latest_by_country__dbt_tmp"
    
    
  as (
    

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
FROM "gedw"."warehouse"."fact_macro_observation" f
JOIN "gedw"."warehouse"."dim_country"   c ON f.country_key   = c.country_key
JOIN "gedw"."warehouse"."dim_indicator" i ON f.indicator_key = i.indicator_key
JOIN "gedw"."warehouse"."dim_source"    s ON f.source_key    = s.source_key
JOIN "gedw"."warehouse"."dim_date"      d ON f.date_key      = d.date_key
WHERE f.value IS NOT NULL
  AND (c.country_key, i.indicator_key, s.source_key, d.date_key) IN (
      SELECT country_key, indicator_key, source_key, MAX(date_key)
      FROM "gedw"."warehouse"."fact_macro_observation"
      WHERE value IS NOT NULL
      GROUP BY country_key, indicator_key, source_key
  )
  );