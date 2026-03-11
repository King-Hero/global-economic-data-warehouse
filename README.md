# Global Economic Intelligence System

A Python-based economic data pipeline and intelligence generator that collects macroeconomic indicators from the World Bank API, transforms them into analytical datasets, and automatically produces visual and natural-language economic insights.

This project demonstrates data engineering, analytics pipelines, and automated reporting in a structured, production-style workflow.

## System Architecture

```mermaid
flowchart TD

A[World Bank API] --> B[Ingestion Script<br>ingest_world_bank.py]

B --> C[Raw Dataset<br>data/raw]

C --> D[Transformation Script<br>transform_indicators.py]

D --> E[Processed Dataset<br>macro_indicators_clean.csv]

E --> F[Trend Analysis<br>analyze_macro.py]
E --> G[Country Comparison<br>country_comparison_report.py]
E --> H[Insight Generator<br>insight_generator.py]

F --> I[Charts<br>results/*.png]
G --> J[Comparison Report<br>results/*.csv]
H --> K[Economic Insights<br>results/*.txt]
```

## What This Project Demonstrates

- API data ingestion from the World Bank
- Data pipeline design
- Data transformation and modeling preparation
- Cross-country economic analysis
- Automated reporting outputs

## Example Intelligence Output

Example automatically generated report:

Economic Intelligence Report

GDP Growth (2024)
Highest: United States at 2.79%
Lowest: Jamaica at -0.54%

Inflation (2024)
Highest: Jamaica at 5.41%
Lowest: Germany at 2.26%

Unemployment (2025)
Highest: Canada at 6.91%
Lowest: Jamaica at 3.29%

## Initial Data Sources
- World Bank Indicators API
- IMF Data API
- FRED API
- OECD Data Explorer / API

## Sample column data preview

| Country         | Year | GDP Growth (%) | Inflation (%) | Unemployment (%) |
|-----------------|------|---------------|--------------|-----------------|
| Canada          | 1991 | -2.0910550979319 | 5.62586408593005 | 10.316          |
| Germany         | 1992 | 0.890466180427183| 1.49013290374545 | 11.197          |
|Canada	|1993	|2.657706916	|1.865079365|	11.377|
|Canada	|1994	|4.494049295	|0.165562914|	10.395|



## Initial Scope
Phase 1 will focus on collecting and analyzing a small set of indicators for a selected group of countries.

## Candidate Indicators

- GDP growth
- Inflation
- Unemployment
- Exchange rates
- Trade
- Interest rates

## Candidate Countries
- United States
- Canada
- Jamaica
- United Kingdom
- Germany

## Project Structure

```
global-economic-intelligence-system
│
├── src
│   ├── ingest_world_bank.py
│   ├── transform_indicators.py
│   ├── analyze_macro.py
│   ├── country_comparison_report.py
│   └── insight_generator.py
│
├── data
│   ├── raw
│   └── processed
│
├── results
│   ├── GDP_growth.png
│   ├── Inflation.png
│   ├── Unemployment.png
│   ├── country_comparison_2025.csv
│   └── economic_insights_latest_by_indicator.txt
│
├── docs
│   └── architecture.md
│
├── run_pipeline.py
├── requirements.txt
└── README.md
```

## Key Features Demonstrated

This project demonstrates:

- API-based data ingestion
- structured data pipelines
- dataset transformation and cleaning
- cross-country macroeconomic analysis
- automated report generation
- natural-language insight generation

The system is designed to resemble a small economic intelligence platform.


## Future Enhancements

- Automated scheduled data refresh
- Forecasting models for macroeconomic indicators
- Interactive dashboards
- AI-generated economic summaries
- additional data sources (IMF, OECD, FRED)

## Technologies Used

- Python
- Pandas
- Matplotlib
- REST APIs
- Data pipeline architecture

## Author

Built as part of a structured data engineering and analytics portfolio focused on building production-style analytical systems rather than isolated notebooks.

## How to Run

```markdown
## Quick Start

Install dependencies:

```bash
pip install -r requirements.txt

Run the full pipeline:

python run_pipeline.py

Or run scripts individually:

python src/ingest_world_bank.py
python src/transform_indicators.py
python src/analyze_macro.py
python src/country_comparison_report.py
python src/insight_generator.py


---