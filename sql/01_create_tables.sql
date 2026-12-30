
-- =====================================================
-- CLIMATE AND AIR QUALITY GERMANY
-- PostgreSQL Data Warehouse Schema
-- =====================================================

-- 1. City dimension
CREATE TABLE IF NOT EXISTS dim_city (
    city_id SERIAL PRIMARY KEY,
    city_name VARCHAR(100) NOT NULL UNIQUE,
    state_name VARCHAR(100) NOT NULL,
    latitude NUMERIC(10, 6) NOT NULL,
    longitude NUMERIC(10, 6) NOT NULL
);

-- 2. Date dimension
CREATE TABLE IF NOT EXISTS dim_date (
    date_id INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    quarter INTEGER NOT NULL,
    day_of_month INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    day_name VARCHAR(20) NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

-- 3. Daily weather fact
CREATE TABLE IF NOT EXISTS fact_weather_daily (
    city_id INTEGER NOT NULL REFERENCES dim_city(city_id),
    date_id INTEGER NOT NULL REFERENCES dim_date(date_id),
    temperature_max NUMERIC(8, 3),
    temperature_min NUMERIC(8, 3),
    temperature_mean NUMERIC(8, 3),
    precipitation_sum NUMERIC(10, 3),
    wind_speed_max NUMERIC(10, 3),
    PRIMARY KEY (city_id, date_id)
);

-- 4. Hourly air quality fact
CREATE TABLE IF NOT EXISTS fact_air_hourly (
    city_id INTEGER NOT NULL REFERENCES dim_city(city_id),
    date_id INTEGER NOT NULL REFERENCES dim_date(date_id),
    timestamp_utc TIMESTAMPTZ NOT NULL,
    pm10 NUMERIC(12, 4),
    pm2_5 NUMERIC(12, 4),
    nitrogen_dioxide NUMERIC(12, 4),
    ozone NUMERIC(12, 4),
    PRIMARY KEY (city_id, timestamp_utc)
);

-- 5. Daily air quality fact
CREATE TABLE IF NOT EXISTS fact_air_daily (
    city_id INTEGER NOT NULL REFERENCES dim_city(city_id),
    date_id INTEGER NOT NULL REFERENCES dim_date(date_id),
    pm10_mean NUMERIC(12, 4),
    pm10_count INTEGER,
    pm2_5_mean NUMERIC(12, 4),
    pm2_5_count INTEGER,
    nitrogen_dioxide_mean NUMERIC(12, 4),
    nitrogen_dioxide_count INTEGER,
    ozone_max_8h_mean NUMERIC(12, 4),
    PRIMARY KEY (city_id, date_id)
);

-- 6. ETL run log
CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id SERIAL PRIMARY KEY,
    pipeline_name VARCHAR(100) NOT NULL,
    start_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    end_time TIMESTAMPTZ,
    status VARCHAR(30) NOT NULL,
    records_processed BIGINT DEFAULT 0,
    error_message TEXT
);

-- 7. Data quality results
CREATE TABLE IF NOT EXISTS dq_results (
    dq_id SERIAL PRIMARY KEY,
    run_id INTEGER REFERENCES etl_run_log(run_id),
    table_name VARCHAR(100) NOT NULL,
    rule_name VARCHAR(150) NOT NULL,
    failed_records BIGINT DEFAULT 0,
    status VARCHAR(30) NOT NULL,
    checked_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for analysis and dashboard queries
CREATE INDEX IF NOT EXISTS idx_weather_date
ON fact_weather_daily(date_id);

CREATE INDEX IF NOT EXISTS idx_weather_city
ON fact_weather_daily(city_id);

CREATE INDEX IF NOT EXISTS idx_air_hourly_date
ON fact_air_hourly(date_id);

CREATE INDEX IF NOT EXISTS idx_air_daily_date
ON fact_air_daily(date_id);

CREATE INDEX IF NOT EXISTS idx_air_daily_city
ON fact_air_daily(city_id);

CREATE INDEX IF NOT EXISTS idx_date_year_month
ON dim_date(year, month);
