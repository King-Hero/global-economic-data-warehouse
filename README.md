# Global Economic Data Warehouse (GEDW)

![Tests](https://github.com/King-Hero/global-economic-data-warehouse/actions/workflows/test.yml/badge.svg)

A production-style data warehouse that ingests macroeconomic data from three
authoritative sources — World Bank, IMF, and FRED — standardises it into a
canonical dimensional schema, and loads it into a PostgreSQL star schema for
structured analytics.

Built as a portfolio project demonstrating end-to-end data engineering: API
ingestion, canonical transformation, dimensional modelling, surrogate key
resolution, audit logging, data quality validation, and a layered marts
architecture.

---

## Documentation

dbt docs and lineage graph:
https://king-hero.github.io/global-economic-data-warehouse/

---

## Architecture

### Data flow
World Bank API → Raw JSON → Staging (canonical schema) → Warehouse (star schema) → Marts

IMF DataMapper API → Raw JSON → Staging → Warehouse → Marts

FRED API → Raw JSON → Staging → Warehouse → Marts

### Layer definitions
| Layer | Location | Purpose |
|---|---|---|
| Raw | data/raw/ | Immutable source files. Never modified after write. |
| Staging | staging.stg_observations | Canonical schema. Validated. Source-agnostic. |
| Warehouse | warehouse.fact_* + warehouse.dim_* | Star schema. Surrogate keys. Audit trail. |
| Marts | marts.* | Analytical views. Grain-resolved. Query-ready. |

---

## Schema

### Fact tables
- fact_macro_observation — one row per country × indicator × source × date
- fact_ingestion_audit — one row per pipeline stage per source per run

### Dimensions
- dim_country — 7 sovereign nations + country metadata
- dim_indicator — 15 canonical economic indicators
- dim_source — 3 authoritative data sources with trust_tier
- dim_date — calendar spine 1990–2030

### Marts
- mart_latest_by_country — most recent value per country/indicator/source
- mart_annual_snapshot — annual observations only, all sources, cross-comparable
- mart_fred_monthly — high-frequency US macro signals
- mart_source_discrepancy — rows where World Bank and IMF disagree on the same figure

---

## Data sources and indicators

### Sources
| Source | Coverage | Frequency | Key strength |
|---|---|---|---|
| World Bank | 7 countries | Annual | Structural macro: GDP, trade, FDI |
| IMF WEO | 7 countries | Annual + projections | Fiscal: debt, deficit + forward estimates |
| FRED | United States | Daily / Monthly / Quarterly | High-frequency: rates, CPI, yields |

### Canonical indicators (15 total)
| Code | Name | Sources |
|---|---|---|
| GDP_GROWTH_ANNUAL | GDP growth (annual %) | WB, IMF |
| INFLATION_CPI_ANNUAL | Inflation CPI (annual %) | WB, IMF |
| UNEMPLOYMENT_RATE | Unemployment (% labour force) | WB, IMF, FRED |
| GDP_PER_CAPITA_USD | GDP per capita (USD) | WB, IMF |
| FDI_INFLOWS_PCT_GDP | FDI inflows (% GDP) | WB |
| CURRENT_ACCOUNT_PCT_GDP | Current account (% GDP) | WB, IMF |
| TRADE_PCT_GDP | Trade openness (% GDP) | WB |
| FISCAL_BALANCE_PCT_GDP | Fiscal balance (% GDP) | IMF |
| GROSS_PUBLIC_DEBT_PCT_GDP | Gross public debt (% GDP) | IMF |
| INTEREST_RATE_POLICY | US federal funds rate (%) | FRED |
| US_CPI_INDEX | US CPI index level | FRED |
| US_TREASURY_10Y | US 10-year treasury yield (%) | FRED |
| US_GDP_NOMINAL_QTR | US GDP nominal quarterly ($B) | FRED |
| US_M2_MONEY_SUPPLY | US M2 money supply ($B) | FRED |
| YIELD_SPREAD_10Y2Y | US yield spread 10yr–2yr (%) | FRED |

---

## How to run

### Prerequisites
- Docker
- Python 3.10+
- FRED API key (free at https://fred.stlouisfed.org/docs/api/api_key.html)

### Setup
```bash
# Start PostgreSQL
docker run --name gedw -e POSTGRES_PASSWORD=yourpassword -e POSTGRES_DB=gedw -p 5432:5432 -d postgres:15

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Initialise schema
psql -U postgres -d gedw -h localhost -f sql/ddl/00_schemas.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/01_staging.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/02_dimensions.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/03_facts.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/04_indexes.sql
psql -U postgres -d gedw -h localhost -f sql/ddl/05_marts.sql

# Run full pipeline
python pipeline/run_pipeline.py

# Run tests
pytest tests/ -v
```

---

## Sample queries

See sql/queries/sample_queries.sql for 9 ready-to-run queries including:

- GDP growth by country, latest 5 years
- Cross-country inflation comparison
- Jamaica full macro profile
- Source discrepancy: where World Bank and IMF disagree
- US yield curve monthly history
- Full pipeline audit trail


## Key design decisions

### Single fact table with frequency as attribute
All observations land in one fact table regardless of frequency (daily, monthly,
quarterly, annual). The frequency column makes the grain explicit. This preserves
source fidelity — the warehouse is a faithful record of what each source reported.
Mart views resolve grain for cross-source comparison.

### Canonical indicator registry (indicators.yaml)
A YAML file maps source-specific codes to canonical codes at runtime. Adding a new
source or indicator requires only a YAML change — no code changes to the staging
transform. This is the single source of truth for the indicator catalogue.

### dim_source.trust_tier
Sources are tiered 1–3 by reliability. Currently all three sources are tier 1
(official primary sources). The column exists to support weighted analysis in
downstream models where source credibility matters.

### is_estimate flag
IMF publishes World Economic Outlook projections for future years alongside
historical actuals in the same API response. The is_estimate flag distinguishes
observed data from forward projections so analysts cannot accidentally treat
a forecast as an actual.

### fact_ingestion_audit as a first-class table
Every pipeline run writes structured audit records per source per stage
(INGEST, STAGE, WAREHOUSE). The audit table is queryable — pipeline health
is observable through SQL, not log files.

### Idempotent pipeline
The pipeline can be re-run safely. Dimension seeding uses ON CONFLICT DO NOTHING.
Fact loading uses ON CONFLICT DO UPDATE with is_revised detection. Staging uses
duplicate checking before insert. Re-running produces the same state, not duplicates.

## Project Structure

global-economic-data-warehouse/
├── config/indicators.yaml        Canonical indicator registry
├── data/raw/                     Immutable raw API responses (gitignored)
├── src/
│   ├── ingestion/                API fetch scripts (one per source)
│   ├── staging/                  Transform and validate to canonical schema
│   ├── warehouse/                Dimension seeding and fact load
│   └── utils/                    Shared logger and DB connection
├── sql/
│   ├── ddl/                      Schema creation scripts (run in order 00-05)
│   └── queries/                  Sample analytical queries
├── pipeline/run_pipeline.py      End-to-end orchestrator
└── tests/                        Pytest validation suite (46 tests)

## Author

Michael-Alexander McPherson
Senior Data Analyst | Data Engineer | BI Leader
github.com/King-Hero