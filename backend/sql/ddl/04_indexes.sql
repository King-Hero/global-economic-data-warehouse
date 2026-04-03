CREATE INDEX IF NOT EXISTS idx_fact_country
    ON warehouse.fact_macro_observation (country_key);

CREATE INDEX IF NOT EXISTS idx_fact_indicator
    ON warehouse.fact_macro_observation (indicator_key);

CREATE INDEX IF NOT EXISTS idx_fact_source
    ON warehouse.fact_macro_observation (source_key);

CREATE INDEX IF NOT EXISTS idx_fact_date
    ON warehouse.fact_macro_observation (date_key);

CREATE INDEX IF NOT EXISTS idx_fact_composite
    ON warehouse.fact_macro_observation (country_key, indicator_key, date_key);

CREATE INDEX IF NOT EXISTS idx_stg_canonical
    ON staging.stg_observations (canonical_indicator_code, country_code, period_date);