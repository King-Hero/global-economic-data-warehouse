
  create view "gedw"."marts_marts"."mart_annual_snapshot__dbt_tmp"
    
    
  as (
    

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
    f.load_ts
FROM "gedw"."warehouse"."fact_macro_observation" f
JOIN "gedw"."warehouse"."dim_country"   c ON f.country_key   = c.country_key
JOIN "gedw"."warehouse"."dim_indicator" i ON f.indicator_key = i.indicator_key
JOIN "gedw"."warehouse"."dim_source"    s ON f.source_key    = s.source_key
JOIN "gedw"."warehouse"."dim_date"      d ON f.date_key      = d.date_key
WHERE f.frequency = 'ANNUAL'
  );