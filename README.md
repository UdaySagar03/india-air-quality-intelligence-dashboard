# India Air Quality Intelligence Dashboard

**Resume pitch:** End-to-end data project analyzing Government of India AQI records across Indian states, from cleaned CSV data to an interactive Python dashboard with SQL-driven insights.

## Introduction

Air pollution is a high-impact public health and urban governance problem in India. AQI records are collected across monitoring stations, but the raw files are difficult to use directly because every pollutant is reported as a separate row, values can be missing, and city/state comparisons require aggregation.

This project turns raw station-level AQI data into an intelligence dashboard that helps decision-makers quickly compare pollution levels, identify breach-heavy cities, inspect dominant pollutants, and locate geographic hotspots.

## Business Problem

Public-health teams, city administrators, environmental analysts, and policy researchers need a reliable way to answer four practical questions:

- Which states and cities currently show the highest pollution levels?
- Which pollutants are driving the highest risk in each region?
- How many city-pollutant combinations breach safe limits?
- Where are the geographic hotspots that may need monitoring or intervention?

The dashboard addresses this by combining Python cleaning, SQLite analysis, and interactive Streamlit filters into one workflow.

## Problem Statement

India's air quality data is updated frequently, but raw AQI records are difficult to interpret without cleaning, SQL aggregation, and visual exploration. This project turns pollutant-level station data into recruiter-friendly insights about polluted states, dangerous pollutants, safe-limit breaches, and geographic concentration.

## Dataset Source

The source files for this version are downloaded India AQI CSV datasets from data.gov.in. The live source endpoint returned upstream 502 errors during testing, so this project uses the downloaded government dataset as the reliable source of record.

Current dataset profile:

- Records: 3,308
- States: 30
- Cities: 261
- Stations: 496
- Pollutants: CO, NH3, NO2, OZONE, PM10, PM2.5, SO2
- Safe records: 1,887
- Breach records: 1,212
- Missing pollutant-value records: 209
- Last update timestamp: 21-05-2026 14:00:00

## Tools Used

- Python: pandas, numpy
- SQL: SQLite via `sqlite3`
- Visualization: matplotlib, seaborn, Plotly
- Dashboard: Streamlit
- Notebook workflow: Jupyter

## Pipeline Overview

1. `data/aqi_raw.csv` stores the downloaded government AQI records.
2. `notebooks/02_cleaning.ipynb` cleans numeric fields, parses dates, classifies breaches, and saves `data/aqi_cleaned.csv`.
3. `sql/transformations.sql` contains five SQL queries for ranking, breach detection, volatility, and top-city analysis.
4. `notebooks/03_visualization.ipynb` loads cleaned data into `aqi_database.db`, exports SQL result CSVs, and saves five chart images.
5. `visuals/dashboard.py` serves a single-page interactive Streamlit dashboard from `data/aqi_cleaned.csv`.

## SQL Analysis Highlights

- State-wise pollution ranking using window functions.
- Most dangerous pollutant per state using partitioned ranking.
- City-level safe-limit breach classification with `CASE WHEN`.
- Pollutant volatility by city using min-max spread.
- Top 10 polluted cities overall with pollutant coverage counts.

## How To Run Locally

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

Generate the database and chart images:

```bash
python visuals/create_charts.py
```

Run the dashboard:

```bash
streamlit run app.py
```

## Generated Outputs

- SQLite database: `aqi_database.db`
- SQL result CSVs: `data/sql_results/`
- Static charts:
  - `visuals/top_10_polluted_states.png`
  - `visuals/pollutant_distribution.png`
  - `visuals/safe_vs_breach_cities.png`
  - `visuals/pollution_spread_heatmap.png`
  - `visuals/geographic_scatter.png`

## Chart Preview

![Top 10 polluted states](visuals/top_10_polluted_states.png)

![Pollutant distribution](visuals/pollutant_distribution.png)

![Geographic scatter](visuals/geographic_scatter.png)

## Dashboard Features

- KPI cards for total records, states covered, cities monitored, and breach count.
- Introduction and business-problem section for stakeholder context.
- Light and dark dashboard theme options.
- Sidebar filters for state, pollutant, and safe/breach/all status.
- Top polluted cities bar chart.
- Pollutant breakdown by state.
- Geographic scatter using latitude and longitude.
- Dynamic key insights based on current filters.

## Deployment

Deploy `visuals/dashboard.py` on Streamlit Community Cloud after pushing this repository to GitHub.

Deployment entry point:

```text
app.py
```

The included `runtime.txt`, `requirements.txt`, and `.streamlit/config.toml` are ready for Streamlit Community Cloud.

Live URL:

```text
Add your Streamlit Cloud URL here after deployment.
```

## Resume Bullets

- Built an end-to-end AQI analytics pipeline using Python, SQLite, and Streamlit.
- Built a CSV-backed AQI analytics workflow with data cleaning, SQL transformations, and dashboard visualization.
- Wrote SQL window-function queries to rank states, detect pollutant breaches, and identify high-volatility cities.
- Designed an interactive dashboard with state, pollutant, and breach-status filters for portfolio-ready exploration.
