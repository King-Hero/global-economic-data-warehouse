# 📊 Global Economic Intelligence System

> **One URL. Live macroeconomic intelligence for hedge fund managers and global leaders.**

A fully automated economic data platform that ingests, transforms, and visualises macroeconomic indicators from the World Bank, IMF, FRED, and OECD — with a dense analyst-grade dashboard built for serious financial professionals.

[![Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35-FF4B4B?style=flat-square)](https://streamlit.io)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=flat-square)](https://docker.com)
[![Data Sources](https://img.shields.io/badge/Sources-World_Bank_·_IMF_·_FRED_·_OECD-green?style=flat-square)](#data-sources)

---

## 🚀 Quick Start (One Command)

```bash
# Option A — Docker (recommended, zero setup)
docker compose up

# Option B — Local Python
pip install -r requirements.txt
python run_pipeline.py        # ingest & process data
streamlit run app.py          # launch dashboard
```

Dashboard opens at **http://localhost:8501**

---

## 🎯 What It Does

| Capability | Description |
|---|---|
| **Automated Ingestion** | Pulls live data from World Bank, IMF, FRED, OECD APIs |
| **Pipeline Scheduler** | Auto-refreshes every 24h — no manual runs required |
| **Interactive Dashboard** | Analyst-grade Plotly charts, heatmaps, scatter plots |
| **Country Deep-Dive** | All indicators per country with z-score benchmarking |
| **Intelligence Briefs** | Auto-generated text summaries flagging significant deviations |
| **Export** | One-click CSV download per country/indicator |
| **Cloud-Ready** | Docker + volume mounts — deploy to Railway/Render/AWS with one command |

---

## 📈 Dashboard Views

| Tab | What You See |
|---|---|
| **Overview** | KPI cards, time series, bar comparison, summary table |
| **Trends** | Multi-indicator time series, any combination |
| **Comparison** | Cross-indicator scatter, YoY momentum ranking |
| **Heatmap** | Z-score normalised relative performance + correlation matrix |
| **Country Deep-Dive** | All indicators for one country + automated brief |

---

## 🗄️ Data Sources

| Source | Indicators | Coverage |
|---|---|---|
| **World Bank** | GDP growth, inflation, unemployment, trade, debt, FDI | 180+ countries, 1990–2025 |
| **IMF** | WEO forecasts, fiscal data, balance of payments | 190+ countries |
| **FRED** | US high-frequency series, rates, monetary data | US-focused, 60+ series |
| **OECD** | Advanced economies, structural indicators | 38 member states |

---

## 🏗️ Architecture

```
World Bank API ──┐
IMF API ─────────┤──► Ingest Layer ──► Transform ──► Processed Data
FRED API ────────┤     (per source)     (clean,        (Parquet/CSV)
OECD API ────────┘                       normalize,          │
                                         z-score)            ▼
                                                     Streamlit Dashboard
                                                     (Plotly · Interactive)
                                                            │
                                                            ▼
                                                    Auto Reports + Briefs
```

### Directory Structure

```
global-economic-intelligence-system/
├── 🐳 Dockerfile
├── 🐳 docker-compose.yml
├── .env.example
├── app.py                        ← Streamlit dashboard
├── run_pipeline.py               ← CLI pipeline runner + scheduler
├── requirements.txt
│
├── config/
│   ├── sources.yaml              ← Toggle sources/countries on/off
│   └── indicators.yaml           ← Indicator definitions & API codes
│
├── src/
│   ├── data_sources/
│   │   ├── world_bank.py         ← World Bank ingestion (cache-first)
│   │   ├── imf.py                ← IMF DataMapper (coming)
│   │   ├── fred.py               ← FRED API (coming)
│   │   └── oecd.py               ← OECD SDMX (coming)
│   ├── pipeline/
│   │   ├── transform.py          ← Clean, normalize, z-score
│   │   └── scheduler.py          ← Background auto-refresh
│   ├── analytics/
│   │   └── analyze_macro.py      ← Trends, comparisons, correlations
│   └── reporting/
│       └── insight_generator.py  ← Auto-generated text briefs
│
├── data/
│   ├── raw/                      ← Timestamped raw API responses
│   ├── processed/                ← Cleaned parquet/CSV datasets
│   └── cache/                    ← 24h API response cache
└── results/                      ← Charts, reports, CSVs
```

---

## ☁️ Cloud Deployment (When Ready)

The Docker setup makes this a one-command cloud deploy:

```bash
# Railway
railway up

# Render — connect GitHub repo, set start command:
# streamlit run app.py --server.port=$PORT --server.address=0.0.0.0

# fly.io
fly launch && fly deploy
```

For persistent storage on cloud: swap local volume mounts in `docker-compose.yml`
for S3/GCS bucket mounts or a managed PostgreSQL database — no code changes needed.

---

## 🔑 Environment Variables

Copy `.env.example` to `.env`:

```
FRED_API_KEY=your_key_here   # https://fred.stlouisfed.org/docs/api/api_key.html
```

World Bank, IMF, and OECD public endpoints require no API key.

---

## 🗺️ Roadmap

- [x] World Bank ingestion pipeline
- [x] Interactive Streamlit dashboard (Plotly)
- [x] Docker + docker-compose
- [x] Config-driven source/indicator management
- [x] Z-score benchmarking & heatmaps
- [x] Automated intelligence briefs
- [ ] IMF + FRED + OECD connectors
- [ ] Forecasting module (ARIMA / Prophet)
- [ ] AI-generated narrative briefings (LLM)
- [ ] Cloud deployment (Railway/Render)
- [ ] GitHub Pages product landing page

---

## 👤 Author

Built as a production-style economic intelligence platform demonstrating
end-to-end data engineering, pipeline automation, and analytical product design.

**Technologies:** Python · Pandas · Plotly · Streamlit · Docker · REST APIs · YAML
