-- ============================================================
-- FACT TABLES — GEDW
-- ============================================================

-- ============================================================
-- FACT: MACRO OBSERVATIONS
-- Grain: 1 row per country × indicator × source × date
-- ============================================================

CREATE TABLE IF NOT EXISTS warehouse.fact_macro_observation (
    fact_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Foreign Keys
    country_key        INT NOT NULL,
    indicator_key      INT NOT NULL,
    source_key         INT NOT NULL,
    date_key           INT NOT NULL,

    -- Data attributes
    frequency          TEXT,
    period_label       TEXT,
    value              NUMERIC,
    unit               TEXT,

    -- Metadata
    is_estimate        BOOLEAN DEFAULT FALSE,
    is_revised         BOOLEAN DEFAULT FALSE,
    vintage_ts         TIMESTAMP,
    load_ts            TIMESTAMP DEFAULT NOW(),

    -- Lineage
    stg_id             INT,

    -- Constraints
    CONSTRAINT fk_country
        FOREIGN KEY (country_key)
        REFERENCES warehouse.dim_country (country_key),

    CONSTRAINT fk_indicator
        FOREIGN KEY (indicator_key)
        REFERENCES warehouse.dim_indicator (indicator_key),

    CONSTRAINT fk_source
        FOREIGN KEY (source_key)
        REFERENCES warehouse.dim_source (source_key),

    CONSTRAINT fk_date
        FOREIGN KEY (date_key)
        REFERENCES warehouse.dim_date (date_key),

    -- Prevent duplicates at grain level
    CONSTRAINT uq_fact_macro
        UNIQUE (country_key, indicator_key, source_key, date_key)
);

-- ============================================================
-- FACT: INGESTION AUDIT
-- Tracks pipeline execution across stages
-- ============================================================

CREATE TABLE IF NOT EXISTS warehouse.fact_ingestion_audit (
    audit_id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Metadata
    run_ts             TIMESTAMP DEFAULT NOW(),

    -- Source reference
    source_key         INT,

    -- Pipeline tracking
    pipeline_stage     TEXT NOT NULL,

    -- Metrics
    rows_fetched       INT,
    rows_staged        INT,
    rows_loaded        INT,
    rows_rejected      INT,
    rows_revised       INT,

    -- Status
    status             TEXT,
    error_message      TEXT,

    -- Performance
    duration_seconds   NUMERIC,

    -- Constraints
    CONSTRAINT fk_audit_source
        FOREIGN KEY (source_key)
        REFERENCES warehouse.dim_source (source_key)
);