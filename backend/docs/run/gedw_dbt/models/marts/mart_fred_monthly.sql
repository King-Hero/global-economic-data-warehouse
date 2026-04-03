
  create view "gedw"."marts_marts"."mart_fred_monthly__dbt_tmp"
    
    
  as (
    

SELECT
    i.canonical_code,
    i.canonical_name,
    i.category,
    i.unit,
    d.year,
    d.month,
    d.full_date,
    f.value,
    f.period_label
FROM "gedw"."warehouse"."fact_macro_observation" f
JOIN "gedw"."warehouse"."dim_indicator" i ON f.indicator_key = i.indicator_key
JOIN "gedw"."warehouse"."dim_source"    s ON f.source_key    = s.source_key
JOIN "gedw"."warehouse"."dim_date"      d ON f.date_key      = d.date_key
WHERE s.source_name = 'fred'
  AND f.frequency = 'MONTHLY'
  );