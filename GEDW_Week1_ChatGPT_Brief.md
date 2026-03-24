# GEDW — Week 1 Implementation Brief
## For: ChatGPT | Project: Global Economic Data Warehouse

---

## Context

You are a senior data engineer helping me build a portfolio project called the
**Global Economic Data Warehouse (GEDW)**. This is a production-style data warehouse
built in Python and PostgreSQL. I have an existing GitHub repo that needs to be cleaned
up and restructured. The old direction was a macro dashboard app. We are pivoting to a
pure data warehouse. No dashboards, no ML, no LLM layers — just clean data engineering.

**Your job this week is to complete 5 tasks in order.**

---

## Task 1 — Clean up the repo

First, commit everything as a checkpoint, then create a working branch, then delete the
old files.

```bash
git add -A
git commit -m "chore: pre-pivot checkpoint — old direction archived"
git checkout -b feature/gedw-pivot

git rm app.py inspect_raw_data.py
git rm src/analyze_macro.py src/country_comparison_report.py src/insight_generator.py
git rm -r results/ notebooks/ data/processed/

git commit -m "chore: remove old dashboard and analysis layer — pivoting to DWH"
```

---

## Task 2 — Create this exact folder structure

```
global-economic-data-warehouse/
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── config/
│   └── indicators.yaml
├── data/
│   └── raw/
│       └── .gitkeep
├── src/
│   ├── ingestion/
│   │   └── __init__.py
│   ├── staging/
│   │   └── __init__.py
│   ├── warehouse/
│   │   └── __init__.py
│   └── utils/
│       ├── __init__.py
│       ├── db.py
│       └── logger.py
├── sql/
│   ├── ddl/
│   │   ├── 00_schemas.sql
│   │   ├── 01_staging.sql
│   │   ├── 02_dimensions.sql
│   │   ├── 03_facts.sql
│   │   └── 04_indexes.sql
│   └── queries/
│       └── .gitkeep
├── pipeline/
│   └── run_pipeline.py
└── tests/
    └── test_connection.py
```

All `__init__.py` files should be empty. The `.gitkeep` files are empty placeholder files.

---

## Task 3 — Write these files with exactly this content

### `.gitignore`
```
.env
__pycache__/
*.pyc
*.pyo
.venv/
venv/
data/raw/
*.egg-info/
.DS_Store
```

### `.env.example`
```
# Copy this file to .env and fill in your values. Never commit .env.

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=gedw
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password_here
FRED_API_KEY=your_fred_key_here
```

### `requirements.txt`
```
psycopg2-binary==2.9.9
python-dotenv==1.0.1
requests==2.31.0
pandas==2.2.2
pyyaml==6.0.1
pytest==8.1.1
```

### `src/utils/logger.py`
A standard Python logger. Expose a single function `get_logger(name: str) -> logging.Logger`.
It should use `logging.StreamHandler` to stdout with this format:
`%(asctime)s | %(levelname)-8s | %(name)s | %(message)s`
Date format: `%Y-%m-%d %H:%M:%S`. Set level to INFO. Guard against duplicate handlers.

### `src/utils/db.py`
Load credentials from `.env` using `python-dotenv`. Import `get_logger` from
`src.utils.logger`. Expose two things:

1. `get_connection()` — returns a raw psycopg2 connection using env vars
   `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`.

2. `get_cursor()` — a `@contextmanager` that opens a connection, yields a cursor,
   commits on success, rolls back on any exception, logs errors, and always closes
   the connection.

### `pipeline/run_pipeline.py`
Stub only. Import `get_logger`. Log that the pipeline is starting. Log that each of
the three stages (ingest, stage, warehouse load) is not yet implemented. Log that the
pipeline is complete. Should run without errors.

### `tests/test_connection.py`
A pytest file with exactly these 5 tests:

1. `test_connection` — executes `SELECT 1` using `get_cursor()` and asserts result is 1.

2. `test_schemas_exist` — queries `information_schema.schemata` and asserts that
   `staging`, `warehouse`, and `marts` all exist.

3. `test_tables_exist` — queries `information_schema.tables` and asserts all 7 of
   these tables exist:
   - `staging.stg_observations`
   - `warehouse.dim_country`
   - `warehouse.dim_indicator`
   - `warehouse.dim_source`
   - `warehouse.dim_date`
   - `warehouse.fact_macro_observation`
   - `warehouse.fact_ingestion_audit`

4. `test_fact_has_is_estimate_column` — queries `information_schema.columns` and
   asserts `is_estimate` exists on `warehouse.fact_macro_observation`.

5. `test_dim_country_has_country_type_column` — queries `information_schema.columns`
   and asserts `country_type` exists on `warehouse.dim_country`.

---

## Task 4 — Write the SQL DDL files

Run these against PostgreSQL in order 00 through 04.

### `sql/ddl/00_schemas.sql`
```sql
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE SCHEMA IF NOT EXISTS marts;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
```

### `sql/ddl/01_staging.sql`
```sql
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
    ON staging.stg_observations (source_name, canonical_indicator_code, country_code, period_date);

CREATE INDEX IF NOT EXISTS idx_stg_unprocessed
    ON staging.stg_observations (is_processed) WHERE is_processed = FALSE;
```

### `sql/ddl/02_dimensions.sql`
```sql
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
```

### `sql/ddl/03_facts.sql`
```sql
CREATE TABLE IF NOT EXISTS warehouse.fact_macro_observation (
    observation_key     BIGSERIAL       PRIMARY KEY,
    country_key         INTEGER         NOT NULL
                            REFERENCES warehouse.dim_country(country_key),
    indicator_key       INTEGER         NOT NULL
                            REFERENCES warehouse.dim_indicator(indicator_key),
    source_key          INTEGER         NOT NULL
                            REFERENCES warehouse.dim_source(source_key),
    date_key            INTEGER         NOT NULL
                            REFERENCES warehouse.dim_date(date_key),
    frequency           VARCHAR(20)     NOT NULL,
    period_label        VARCHAR(20),
    value               NUMERIC(20,6),
    unit                VARCHAR(100),
    is_estimate         BOOLEAN         NOT NULL DEFAULT FALSE,
    vintage_ts          TIMESTAMPTZ,
    load_ts             TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    stg_id              BIGINT,
    is_revised          BOOLEAN         NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_observation
        UNIQUE (country_key, indicator_key, source_key, date_key)
);

CREATE TABLE IF NOT EXISTS warehouse.fact_ingestion_audit (
    audit_key           BIGSERIAL       PRIMARY KEY,
    source_key          INTEGER
                            REFERENCES warehouse.dim_source(source_key),
    run_ts              TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    run_id              UUID            NOT NULL DEFAULT gen_random_uuid(),
    pipeline_stage      VARCHAR(50)     NOT NULL,
    rows_fetched        INTEGER,
    rows_staged         INTEGER,
    rows_loaded         INTEGER,
    rows_rejected       INTEGER,
    rows_revised        INTEGER,
    status              VARCHAR(20)     NOT NULL
                            CHECK (status IN ('SUCCESS', 'PARTIAL', 'FAILED')),
    error_message       TEXT,
    duration_seconds    NUMERIC(10,2)
);
```

### `sql/ddl/04_indexes.sql`
```sql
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
```

---

## Task 5 — Set up PostgreSQL and verify everything

### Start PostgreSQL via Docker
```bash
docker run --name gedw \
  -e POSTGRES_PASSWORD=yourpassword \
  -e POSTGRES_DB=gedw \
  -p 5432:5432 \
  -d postgres:15
```

### Run DDL files in order
```bash
psql -U postgres -d gedw -h localhost -f sql/ddl/00_schemas.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/01_staging.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/02_dimensions.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/03_facts.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/04_indexes.sql
```

### Create your .env file
Copy `.env.example` to `.env` and fill in the real credentials.

### Install Python dependencies
```bash
pip install -r requirements.txt
```

### Verify
```bash
python pipeline/run_pipeline.py
python -m pytest tests/test_connection.py -v
```

---

## Definition of Done

Week 1 is complete when:

- All 5 pytest tests pass with no errors
- `python pipeline/run_pipeline.py` runs cleanly and prints log messages
- Running `\dt staging.*` and `\dt warehouse.*` in psql shows all 7 tables

---

## What to bring back at the checkpoint

1. Paste the full pytest output showing all 5 tests passing
2. Paste the output of `\dt staging.*` and `\dt warehouse.*` from psql
3. Note any errors encountered and how they were resolved

---

*GEDW Week 1 Brief — Global Economic Data Warehouse — March 2026*
