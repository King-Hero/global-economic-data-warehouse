{{ config(materialized='view') }}

SELECT
    c.country_name,
    c.iso3,
    i.canonical_name,
    i.canonical_code,
    d.year,
    wb.value AS world_bank_value,
    imf.value AS imf_value,
    ROUND(ABS(wb.value - imf.value), 4) AS absolute_difference,
    i.unit
FROM {{ source('warehouse', 'fact_macro_observation') }} wb
JOIN {{ source('warehouse', 'fact_macro_observation') }} imf
    ON wb.country_key   = imf.country_key
   AND wb.indicator_key = imf.indicator_key
   AND wb.date_key      = imf.date_key
JOIN {{ source('warehouse', 'dim_country') }}   c  ON wb.country_key   = c.country_key
JOIN {{ source('warehouse', 'dim_indicator') }} i  ON wb.indicator_key = i.indicator_key
JOIN {{ source('warehouse', 'dim_date') }}      d  ON wb.date_key      = d.date_key
JOIN {{ source('warehouse', 'dim_source') }}    s1 ON wb.source_key    = s1.source_key
JOIN {{ source('warehouse', 'dim_source') }}    s2 ON imf.source_key   = s2.source_key
WHERE s1.source_name = 'world_bank'
  AND s2.source_name = 'imf'
  AND wb.value IS NOT NULL
  AND imf.value IS NOT NULL
  AND LOWER(TRIM(wb.value::text)) <> 'nan'
  AND LOWER(TRIM(imf.value::text)) <> 'nan'