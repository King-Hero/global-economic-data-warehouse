{{ config(materialized='view') }}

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
FROM {{ source('warehouse', 'fact_macro_observation') }} f
JOIN {{ source('warehouse', 'dim_indicator') }} i ON f.indicator_key = i.indicator_key
JOIN {{ source('warehouse', 'dim_source') }}    s ON f.source_key    = s.source_key
JOIN {{ source('warehouse', 'dim_date') }}      d ON f.date_key      = d.date_key
WHERE s.source_name = 'fred'
  AND f.frequency = 'MONTHLY'