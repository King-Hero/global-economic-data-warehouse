# Experiments Log

## Experiment 001
Name: Source selection and starter indicator design

Objective:
Select the first official data source and define the smallest useful indicator set.

Notes:
Start with a simple, low-risk, high-value analytical scope.

Decision:
Begin with World Bank indicators for cross-country comparison, then expand to IMF/FRED/OECD.

## Experiment 002
Name: Initial World Bank ingestion

Objective:
Pull the first macroeconomic starter dataset for five countries and three indicators.

Result:
Successfully ingested annual indicator data from the World Bank API and saved a raw CSV extract.

Notes:
The first ingestion establishes the project’s external data source and standard row-level schema.

##Experiment 003
Name: Initial dataset inspection

Objective
Understand the structure of the ingested World Bank dataset.

Findings
Dataset contains ~990 rows covering GDP growth, inflation, and unemployment for five countries.

Next step
Create cleaned dataset and standardized schema.

##Experiment 004
Name: Dataset transformation

Objective:
Convert raw API dataset into clean analytical format.

Result:
Created pivoted dataset with indicators as columns.

Next step:
Perform cross-country trend analysis.

##Experiment 005
Name: Cross-country macroeconomic analysis

Objective:
Visualize macroeconomic indicators across selected countries.

Result:
Generated comparative charts for GDP growth, inflation, and unemployment and saved
to results/.

Insight:
Dataset now supports cross-country economic trend analysis.

## Experiment 006
Name: Country comparison report

Objective:
Generate a latest-year country comparison report from the processed macro dataset.

Result:
Created a reusable script that filters the latest year, compares countries, and exports a ranked CSV report.

Next step:
Add narrative insights and summary statistics for executive reporting.

## Experiment 007
Name: Natural language insight generation

Objective:
Generate a human-readable economic summary from the latest processed macro dataset.

Result:
Built a rule-based insight generator and added missing-data handling for indicators not yet available in the latest year.

Observation:
For 2025, unemployment data is available, while GDP growth and inflation are not yet available in the processed dataset.

Next step:
Enhance the script to use the latest available year for each indicator separately.

## Experiment 008
Name: Indicator-specific latest-year insight generation

Objective:
Improve the natural language reporting layer by allowing each indicator to use its own latest available year.

Result:
Updated the insight generator to produce more complete summaries even when indicator publication schedules differ.

Next step:
Convert the report into a cleaner markdown or HTML output for GitHub presentation.

## Experiment 009
Name: Country macro profile engine

Objective:
Create country-level macro profiles from the processed dataset using normalized scores.

Result:
Generated country-level growth, inflation pressure, and labor market scores, along with an overall macro profile table.

Next step:
Separate opportunity and risk scoring, then add macro regime classification.