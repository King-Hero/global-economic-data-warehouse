CREATE TABLE IF NOT EXISTS warehouse.dim_country (
    country_key     SERIAL          PRIMARY KEY,
    iso3            CHAR(3)         NOT NULL UNIQUE,
    iso2            CHAR(2),
    country_name    VARCHAR(255)    NOT NULL,
    country_type    VARCHAR(30)     NOT NULL DEFAULT 'SOVEREIGN',
    region          VARCHAR(100),
    sub_region      VARCHAR(100),
    income_group    VARCHAR(100),
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS warehouse.dim_indicator (
    indicator_key       SERIAL          PRIMARY KEY,
    canonical_code      VARCHAR(100)    NOT NULL UNIQUE,
    canonical_name      VARCHAR(255)    NOT NULL,
    category            VARCHAR(100),
    subcategory         VARCHAR(100),
    unit                VARCHAR(100),
    frequency           VARCHAR(20),
    higher_is_better    BOOLEAN,
    description         TEXT,
    is_active           BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS warehouse.dim_source (
    source_key      SERIAL          PRIMARY KEY,
    source_name     VARCHAR(100)    NOT NULL UNIQUE,
    source_url      VARCHAR(500),
    trust_tier      SMALLINT        NOT NULL DEFAULT 1
                        CHECK (trust_tier BETWEEN 1 AND 3),
    description     TEXT,
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS warehouse.dim_date (
    date_key        INTEGER         PRIMARY KEY,
    full_date       DATE            NOT NULL UNIQUE,
    year            SMALLINT        NOT NULL,
    quarter         SMALLINT        NOT NULL,
    month           SMALLINT        NOT NULL,
    month_name      VARCHAR(20)     NOT NULL,
    day_of_month    SMALLINT        NOT NULL,
    day_of_week     SMALLINT        NOT NULL,
    day_name        VARCHAR(20)     NOT NULL,
    week_of_year    SMALLINT        NOT NULL,
    is_weekend      BOOLEAN         NOT NULL,
    is_year_end     BOOLEAN         NOT NULL
);