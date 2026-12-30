# Climate & Air Quality Germany 🌍

## Project Overview

Climate & Air Quality Germany is an end-to-end data analytics project that explores historical weather patterns, temperature trends, and air pollution across 16 major German cities from 2015 to 2025.

The project integrates data engineering, ETL automation, PostgreSQL database management, data quality validation, and interactive visualization through Streamlit.

## Project Objectives

- Analyze long-term temperature and climate trends.
- Identify heatwave patterns across German cities.
- Compare weather conditions between cities.
- Monitor air pollution indicators.
- Explore relationships between weather conditions and air quality.
- Build a reliable and automated ETL pipeline.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| Database | PostgreSQL |
| Database Integration | SQLAlchemy |
| Data Quality | Pandera |
| ETL Orchestration | Prefect |
| Visualization | Plotly |
| Dashboard | Streamlit |
| Testing | Pytest |
| API Integration | Open-Meteo |

## Dataset Overview

- **Geographical coverage:** 16 German cities
- **Historical period:** 2015–2025
- **Daily weather records:** 64,288
- **Weather indicators:** Mean, minimum and maximum temperature, precipitation and maximum wind speed.
- **Air quality indicators:** PM2.5, PM10, nitrogen dioxide and ozone.

## Dashboard Features

### 1. Overview
Displays key climate and air quality indicators through interactive KPI cards and visualizations.

### 2. Heatwave Calendar
Explores heatwave patterns and temperature extremes over time.

### 3. Warming Stripes
Visualizes historical temperature changes through a warming stripes representation.

### 4. City Comparison
Compares temperature, precipitation and other weather indicators across German cities.

### 5. Air Quality
Analyzes PM2.5, PM10, nitrogen dioxide and ozone pollution indicators.

### 6. Weather vs Pollution
Explores relationships between weather conditions and air pollution.

### 7. Data Health
Monitors data completeness, coverage and quality across the datasets.

## ETL Pipeline

The project follows an end-to-end ETL architecture:

1. **Extract:** Collect weather and air quality data using APIs.
2. **Transform:** Clean, process and aggregate raw datasets.
3. **Load:** Store processed datasets in PostgreSQL.
4. **Data Quality:** Validate processed datasets using automated quality checks.
5. **Orchestration:** Manage the pipeline using Prefect.

## Database Design

The PostgreSQL database uses a dimensional model with:

- `dim_city`
- `dim_date`
- `fact_weather_daily`
- `fact_air_daily`

## Data Quality Results

- Total validation rules: 14
- Passed: 14
- Failed: 0
- Overall pipeline status: SUCCESS

## Project Structure

```text
Climate-and-Air-Quality-Germany/
│
├── app/
│   └── app.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── sql/
│
├── src/
│   ├── extract/
│   ├── load/
│   ├── quality/
│   └── transform/
│
├── requirements.txt
├── .gitignore
├── README.md
│
└── test_*.py
```

## How to Run the Project Locally

### 1. Clone the repository

```bash
git clone https://github.com/ritikashetye189/Climate-and-Air-Quality-Germany.git
cd Climate-and-Air-Quality-Germany
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root and configure your PostgreSQL database connection.

Do not upload database credentials to GitHub.

### 6. Run the Streamlit dashboard

```bash
python -m streamlit run app/app.py
```

## Key Outcomes

- Built an end-to-end climate and air quality analytics solution.
- Processed more than 64,000 daily weather records.
- Integrated multiple environmental indicators.
- Implemented automated data quality validation.
- Developed an interactive seven-page Streamlit dashboard.
- Used PostgreSQL for structured analytical data storage.

## Author

**Ritika Shetye**

GitHub: [ritikashetye189](https://github.com/ritikashetye189)