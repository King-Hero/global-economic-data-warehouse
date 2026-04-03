# Global Economic Intelligence System

![Tests](https://github.com/King-Hero/global-economic-data-warehouse/actions/workflows/test.yml/badge.svg)

A production-style macroeconomic intelligence platform that ingests data from multiple public sources, standardizes it into a canonical warehouse model, and serves decision-ready views for strategy and technical stakeholders.

This project is built around two business questions:

- Where should we expand?
- Which markets are risky?

## What The System Does

The platform combines:

- World Bank for broad structural country indicators
- IMF for macro forecasts and fiscal indicators
- FRED for higher-frequency US monetary and market signals

It turns those sources into a layered analytics system:

```text
World Bank API ─┐
IMF API        ─┼──> Raw ingestion layer
FRED API       ─┘

Raw layer
   ↓
Staging layer (canonical schema)
   ↓
Warehouse layer (dimensions + facts)
   ↓
Marts layer (decision-ready views)
   ↓
Dashboard / product layer
```

## Repository Layout

The repo is now organized around separate backend and frontend surfaces.

```text
global-economic-intelligence-system/
├── backend/
│   ├── config/
│   ├── data/
│   ├── docs/
│   ├── gedw_dbt/
│   ├── pipeline/
│   ├── sql/
│   ├── src/
│   └── tests/
├── frontend/
│   ├── dashboard/
│   └── requirements.txt
├── .github/
│   └── workflows/
└── README.md
```

## Backend

`backend/` contains the data platform:

- source ingestion logic
- staging transformations
- warehouse loading
- data quality checks
- dbt project and generated docs
- SQL DDL
- raw source files
- automated tests

Important paths:

- `backend/config/indicators.yaml`
- `backend/pipeline/run_pipeline.py`
- `backend/sql/ddl/`
- `backend/src/`
- `backend/tests/`
- `backend/gedw_dbt/`

## Frontend

`frontend/` contains the Streamlit app layer.

There are currently two dashboard files:

- `frontend/dashboard/app.py`
  This is the main stable app.
- `frontend/dashboard/app_executive_v2.py`
  This is a parallel experimental concept focused on executive framing, confidence scoring, trust signals, and AI-ready product direction.

Keeping both lets us compare the current production-style interface with the more ambitious executive version without forcing an immediate merge.

## Core Warehouse Objects

Main warehouse entities include:

- `warehouse.fact_macro_observation`
- `warehouse.fact_ingestion_audit`
- `warehouse.dim_country`
- `warehouse.dim_indicator`
- `warehouse.dim_source`
- `warehouse.dim_date`

Main marts include:

- `marts.mart_latest_by_country`
- `marts.mart_annual_snapshot`
- `marts.mart_fred_monthly`
- `marts.mart_source_discrepancy`

## Product Views

The stable product experience focuses on:

- market opportunity vs risk analysis
- latest macro snapshots
- source discrepancy visibility
- pipeline and audit monitoring

The experimental executive app adds:

- strategy profiles
- recommendation framing
- evidence confidence concepts
- governance and trust surfaces
- AI-ready product direction

## Local Setup

### 1. Install dependencies

Backend:

```powershell
pip install -r backend/requirements.txt
```

Frontend:

```powershell
pip install -r frontend/requirements.txt
```

### 2. Configure environment variables

Create a `.env` file at repo root or use `backend/.env`.

Required values:

```text
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=gedw
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password_here
FRED_API_KEY=your_fred_key_here
```

### 3. Run the database DDL

```powershell
psql -U postgres -d gedw -h localhost -f backend/sql/ddl/00_schemas.sql
psql -U postgres -d gedw -h localhost -f backend/sql/ddl/01_staging.sql
psql -U postgres -d gedw -h localhost -f backend/sql/ddl/02_dimensions.sql
psql -U postgres -d gedw -h localhost -f backend/sql/ddl/03_facts.sql
psql -U postgres -d gedw -h localhost -f backend/sql/ddl/04_indexes.sql
psql -U postgres -d gedw -h localhost -f backend/sql/ddl/05_marts.sql
```

### 4. Run the pipeline

```powershell
python -m backend.pipeline.run_pipeline
```

### 5. Run tests

From repo root:

```powershell
pytest backend/tests -v
```

From inside `backend/`:

```powershell
pytest tests -v
```

### 6. Run dbt

```powershell
cd backend/gedw_dbt
dbt debug
dbt run
dbt test
dbt docs generate
```

### 7. Launch the dashboard

Stable app:

```powershell
streamlit run frontend/dashboard/app.py
```

Executive concept app:

```powershell
streamlit run frontend/dashboard/app_executive_v2.py
```

## CI

GitHub Actions runs the main test workflow from:

- `.github/workflows/test.yml`

That workflow installs backend and frontend dependencies, builds the database, runs the pipeline, runs dbt, and executes the backend test suite.

## Documentation

Generated dbt docs live under:

- `backend/docs/`

Published docs URL:

https://king-hero.github.io/global-economic-data-warehouse/

## Current Positioning

This project already demonstrates:

- data engineering
- analytics engineering
- dimensional modeling
- observability
- quality validation
- product thinking

The current direction is to keep the stable warehouse and dashboard intact while also exploring a more executive-grade and AI-ready product layer in parallel.
