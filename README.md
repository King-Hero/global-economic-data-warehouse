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
- FastAPI application layer
- staging transformations
- warehouse loading
- data quality checks
- dbt project and generated docs
- SQL DDL
- raw source files
- automated tests

Important paths:

- `backend/app/main.py`
- `backend/app/api/routes/`
- `backend/app/services/`
- `backend/app/repositories/`
- `backend/app/schemas/`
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
- `frontend/dashboard/app_api_v1.py`
  This is the API-backed product console that uses the FastAPI layer for rankings, comparison, forecasting, QA, and operational monitoring.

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
GEIS_QA_MODE=auto
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_TIMEOUT_SECONDS=20
OLLAMA_NUM_PREDICT=220
```

For local free LLM-backed QA, the recommended starting model is `qwen2.5:7b` through Ollama. If Ollama is unavailable, `GEIS_QA_MODE=auto` falls back to deterministic grounded answers.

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

### 5. Run the API locally

```powershell
uvicorn app.main:app --reload --app-dir backend
```

Base Phase 1 endpoints:

- `GET /health`
- `GET /system/health`
- `GET /countries`
- `GET /indicators`
- `GET /datamarts/{mart_name}`
- `GET /country/{country_code}/profile`
- `POST /forecast/run`
- `GET /forecast/results/{run_id}`
- `POST /qa/ask`
- `POST /qa/explain-forecast`

QA modes:

- `template`
  deterministic retrieval-grounded answers only
- `auto`
  retrieval-grounded answers with optional local Ollama generation and template fallback
- `ollama`
  retrieval-grounded answers that require a local Ollama model

### 6. Run tests

From repo root:

```powershell
pytest backend/tests -v
```

From inside `backend/`:

```powershell
pytest tests -v
```

## Built-In Test Coverage

The project already includes a built-in backend test suite under:

- `backend/tests/`

These tests are meant to answer two practical questions:

- Is the system running the way it should?
- If something broke, where did it break?

Current test files are grouped by system layer:

- `test_connection.py`
  Verifies database connectivity, required schemas, required tables, and expected columns.
- `test_week2.py`
  Verifies seeded dimensions, staging loads, and audit records for the earlier warehouse stages.
- `test_week3.py`
  Verifies fact table loading, foreign key integrity, source validity, and warehouse audit behavior.
- `test_week4.py`
  Verifies IMF raw files, staging behavior, projection flags, fiscal indicators, and IMF audit records.
- `test_week5.py`
  Verifies FRED raw files, high-frequency staging behavior, fact loading, and FRED audit records.
- `test_week6.py`
  Verifies marts, sample analytical queries, and high-level repository sanity checks.
- `test_week7.py`
  Verifies dbt model outputs and quality checks.
- `test_week8.py`
  Verifies dashboard-facing query patterns and country-level reporting outputs.
- `test_week9.py`
  Verifies repo-level project artifacts such as workflows, dbt files, docs presence, and README references.
- `test_phase1_api.py`
  Verifies the FastAPI architecture foundation and base metadata/datamart endpoints.
- `test_phase2_forecasting.py`
  Verifies forecast execution, persistence, retrieval, and forecast endpoint behavior.
- `test_phase3_qa.py`
  Verifies retrieval-grounded QA behavior, forecast explanation, and refusal behavior for unsupported requests.
- `test_phase4_product_api.py`
  Verifies the product-facing API additions, including system health and OpenAPI exposure for the integrated product routes.

This structure makes it easier to narrow failures quickly. For example:

- if ingestion or source-file handling breaks, start with `test_week4.py` or `test_week5.py`
- if marts or decision views break, start with `test_week6.py`
- if dbt or quality logic breaks, start with `test_week7.py`
- if app-facing outputs break, start with `test_week8.py`
- if repo structure or CI references break, start with `test_week9.py`
- if API routing or request/response behavior breaks, start with `test_phase1_api.py`
- if forecasting breaks, start with `test_phase2_forecasting.py`
- if grounded QA or safe-answer behavior breaks, start with `test_phase3_qa.py`
- if the product-facing API layer breaks, start with `test_phase4_product_api.py`

Run targeted checks like this:

```powershell
pytest backend/tests/test_week6.py -v
pytest backend/tests/test_week8.py -v
pytest backend/tests/test_week9.py -v
pytest backend/tests/test_phase1_api.py -v
pytest backend/tests/test_phase2_forecasting.py -v
pytest backend/tests/test_phase3_qa.py -v
pytest backend/tests/test_phase4_product_api.py -v
```

From inside `backend/`:

```powershell
pytest tests/test_week6.py -v
pytest tests/test_week8.py -v
pytest tests/test_week9.py -v
pytest tests/test_phase1_api.py -v
pytest tests/test_phase2_forecasting.py -v
pytest tests/test_phase3_qa.py -v
pytest tests/test_phase4_product_api.py -v
```

Recommended validation flow after changes:

1. Run the most relevant targeted test file for the area you changed.
2. Run `pytest backend/tests -v` before committing larger changes.
3. If a failure appears, use the test file grouping above to identify the broken layer quickly.

### 7. Run dbt

```powershell
cd backend/gedw_dbt
dbt debug
dbt run
dbt test
dbt docs generate
```

### 8. Launch the dashboard

Stable app:

```powershell
streamlit run frontend/dashboard/app.py
```

Executive concept app:

```powershell
streamlit run frontend/dashboard/app_executive_v2.py
```

API-backed product console:

```powershell
streamlit run frontend/dashboard/app_api_v1.py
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

Additional local AI design notes:

- `backend/docs/local_llm_hybrid_qa.md`

## Current Positioning

This project already demonstrates:

- data engineering
- analytics engineering
- dimensional modeling
- observability
- quality validation
- product thinking

The current direction is to keep the stable warehouse and dashboard intact while also exploring a more executive-grade and AI-ready product layer in parallel.
