# Global Economic Data Warehouse (GEDW)

![Tests](https://github.com/King-Hero/global-economic-data-warehouse/actions/workflows/test.yml/badge.svg)

A production-style economic intelligence platform that ingests macroeconomic data from multiple authoritative sources, standardises it into a canonical warehouse model, and serves decision-ready views for strategy and technical stakeholders.

This project is built to answer two business questions:

- **Where should we expand?**
- **Which markets are risky?**

It does that through a layered architecture spanning ingestion, staging, warehouse modelling, marts, data quality checks, dbt documentation, CI/CD, and a Streamlit product layer.

---

## What this project is

GEDW is a **multi-source macroeconomic intelligence platform** built on:

- **World Bank** for broad structural country indicators
- **IMF** for macro forecasts and fiscal indicators
- **FRED** for higher-frequency US market and monetary signals

It is designed as a portfolio-grade system that demonstrates:

- data engineering
- analytics engineering
- dimensional modelling
- pipeline observability
- data quality validation
- decision-product design

---

## Core product

### Market Opportunity Scanner

The product layer is designed for two audiences:

#### 1. Strategy team
Used to identify:
- high-opportunity markets
- high-risk markets
- macro drivers behind attractiveness and risk

#### 2. Technical team
Used to confirm:
- the warehouse is loading correctly
- source discrepancies are visible
- audit trails and pipeline health are intact

---

## Business questions

### Strategy team
- Which markets show the strongest combination of growth and stability?
- Which markets carry elevated inflation, debt, or external balance risk?
- Where should the business prioritise expansion?

### Technical team
- Is the warehouse loading reliably?
- Are source-level discrepancies visible and explainable?
- Are marts, dbt models, and pipeline audits functioning correctly?

## Architecture

```text
World Bank API ─┐
IMF API        ─┼──> Raw JSON files
FRED API       ─┘

Raw Layer
   ↓
Staging Layer (canonical schema)
   ↓
Warehouse Layer (dimensions + facts)
   ↓
Marts Layer (decision-ready views)
   ↓
dbt models + quality checks
   ↓
Streamlit product layer
```
## Warehouse Design

### Fact Table

`warehouse.fact_macro_observation`

Grain:
- One row per **country × indicator × source × date**

Key attributes:
- `value` → observed macroeconomic value
- `is_estimate` → indicates projections (primarily IMF)
- `is_revised` → indicates updated values
- `frequency` → annual, quarterly, monthly, daily
- `period_label` → human-readable time reference

---

### Audit Fact

`warehouse.fact_ingestion_audit`

Tracks pipeline execution:

- `rows_fetched`
- `rows_staged`
- `rows_loaded`
- `rows_rejected`
- `rows_revised`
- `pipeline_stage`
- `source`
- `status`
- `duration_seconds`

This enables full pipeline observability and validation.

---

### Dimensions

- `warehouse.dim_country`
- `warehouse.dim_indicator`
- `warehouse.dim_source`
- `warehouse.dim_date`

These standardise all incoming data into a consistent analytical structure.

---

## Data Sources

### World Bank
Used for:
- GDP growth
- inflation
- unemployment
- current account
- trade
- FDI
- GDP per capita

---

### IMF
Used for:
- GDP growth
- inflation
- unemployment
- GDP per capita
- current account
- fiscal balance
- gross public debt

Includes forward-looking projections.

---

### FRED
Used for:
- policy rate
- CPI index
- 10Y Treasury yield
- US GDP (quarterly)
- M2 money supply
- yield spread (10Y–2Y)

FRED provides higher-frequency macroeconomic signals, primarily for the US.

---

## Canonical Indicators

Indicators are defined in:

config/indicators.yaml


This file acts as the **source of truth** for:

- indicator definitions
- source mappings
- naming standardisation

Examples include:

- GDP Growth
- Inflation
- Unemployment
- GDP Per Capita
- Current Account
- Public Debt
- Fiscal Balance
- Policy Rate
- US CPI
- US GDP
- M2
- Yield Spread

---

## Marts

### `marts.mart_latest_by_country`

Latest available value per:
- country
- indicator
- source

Used for:
- KPI summaries
- latest macro snapshot
- quick decision support

---

### `marts.mart_annual_snapshot`

Clean annual macroeconomic time series.

Used for:
- trend analysis
- scoring models
- cross-country comparisons

---

### `marts.mart_fred_monthly`

Monthly and higher-frequency macro signals.

Used for:
- market context
- financial signals
- macro monitoring

---

### `marts.mart_source_discrepancy`

Compares World Bank vs IMF values.

Fields include:
- `world_bank_value`
- `imf_value`
- `absolute_difference`

Used for:
- trust validation
- data reconciliation
- highlighting inconsistencies

## Product Views

### 1. Market Intelligence

Built for strategy teams.

Includes:
- Market opportunity vs risk matrix
- Top expansion markets
- Highest risk markets
- Market drilldown
- Latest macro snapshot
- Correlation matrix
- Indicator comparison analysis

This view answers:

- Where should we expand?
- Which markets are risky?

---

### 2. Data & System Health

Built for technical teams.

Includes:
- Pipeline status
- Rows loaded by source and stage
- Source discrepancy analysis
- Audit trail

This view answers:

- Is the pipeline working?
- Can we trust the data?

---

## Scoring Logic

A simple and interpretable scoring model is used.

### Opportunity Score
Derived from:
- GDP growth
- GDP per capita (scaled)
- unemployment (inverted)

### Risk Score
Derived from:
- inflation
- public debt
- current account weakness

Markets are classified into:
- **Expand**
- **Monitor**
- **High Risk**

---

## Project Structure

```text
global-economic-data-warehouse/
├── config/
│   └── indicators.yaml
├── data/
│   └── raw/
├── dashboard/
│   ├── app.py
│   └── requirements_dashboard.txt
├── gedw_dbt/
│   ├── dbt_project.yml
│   └── models/
├── pipeline/
│   └── run_pipeline.py
├── sql/
│   ├── ddl/
│   └── queries/
├── src/
│   ├── ingestion/
│   ├── staging/
│   ├── warehouse/
│   ├── quality/
│   └── utils/
├── tests/
├── docs/
└── README.md
```
## How to Run Locally

### 1. Start PostgreSQL

Use Docker or your local PostgreSQL instance.

---

### 2. Install dependencies

pip install -r requirements.txt

---

### 3. Configure environment variables

Create a `.env` file in the root of the project:

POSTGRES_HOST=localhost  
POSTGRES_PORT=5432  
POSTGRES_DB=gedw  
POSTGRES_USER=postgres  
POSTGRES_PASSWORD=your_password  
FRED_API_KEY=your_fred_api_key  

---

### 4. Run DDL

psql -U postgres -d gedw -h localhost -f sql/ddl/00_schemas.sql  
psql -U postgres -d gedw -h localhost -f sql/ddl/01_staging.sql  
psql -U postgres -d gedw -h localhost -f sql/ddl/02_dimensions.sql  
psql -U postgres -d gedw -h localhost -f sql/ddl/03_facts.sql  
psql -U postgres -d gedw -h localhost -f sql/ddl/04_indexes.sql  
psql -U postgres -d gedw -h localhost -f sql/ddl/05_marts.sql  

---

### 5. Run pipeline

python pipeline/run_pipeline.py  

---

### 6. Run tests

pytest tests/ -v  

---

### 7. Run dbt

cd gedw_dbt  
dbt debug  
dbt run  
dbt test  
dbt docs generate  

---

### 8. Launch dashboard

streamlit run dashboard/app.py  

---

## CI/CD

GitHub Actions workflows handle:

- database setup  
- pipeline execution  
- test execution  
- dbt runs and tests  
- documentation generation  

---

## Documentation

dbt documentation:

https://king-hero.github.io/global-economic-data-warehouse/

---

## Status

The system currently includes:

- multi-source ingestion  
- canonical staging layer  
- dimensional warehouse  
- marts  
- discrepancy analysis  
- dbt integration  
- quality testing  
- CI/CD workflows  
- Streamlit product layer  

---

## Why This Project Matters

Most data projects stop at:

- a notebook  
- a dashboard  
- a model  

This project demonstrates a full **decision-ready data platform** that is:

- reproducible  
- testable  
- observable  
- business-aligned  

---

## Author

Michael-Alexander McPherson  
Senior Data Analyst | Data Science & Data Platform Builder  
GitHub: https://github.com/King-Hero
