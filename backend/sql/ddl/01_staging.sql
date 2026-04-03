CREATE TABLE IF NOT EXISTS staging.stg_observations (
    id                          BIGSERIAL       PRIMARY KEY,
    source_name                 VARCHAR(100)    NOT NULL,
    source_indicator_code       VARCHAR(100)    NOT NULL,
    canonical_indicator_code    VARCHAR(100)    NOT NULL,
    canonical_indicator_name    VARCHAR(255)    NOT NULL,
    country_code                CHAR(3)         NOT NULL,
    country_name                VARCHAR(255),
    period_date                 DATE            NOT NULL,
    year                        SMALLINT        NOT NULL,
    frequency                   VARCHAR(20)     NOT NULL,
    value                       NUMERIC(20,6),
    unit                        VARCHAR(100),
    vintage_ts                  TIMESTAMPTZ,
    load_ts                     TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    is_processed                BOOLEAN         NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_stg_source
    ON staging.stg_observations (source_indicator_code, canonical_indicator_code, country_code, period_date);

CREATE INDEX IF NOT EXISTS idx_stg_unprocessed
    ON staging.stg_observations (is_processed) WHERE is_processed = FALSE;