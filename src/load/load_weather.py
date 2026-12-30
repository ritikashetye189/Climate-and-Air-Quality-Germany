
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv
import os

# Load database credentials
load_dotenv()

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    database=os.getenv("DB_NAME")
)

engine = create_engine(DB_URL)

# Read processed weather data
df = pd.read_csv("data/processed/weather_daily.csv")

# Convert date column
df["date"] = pd.to_datetime(df["date"]).dt.date

# Load city and date IDs
with engine.connect() as conn:
    cities = pd.read_sql(
        "SELECT city_id, city_name FROM dim_city",
        conn
    )

    dates = pd.read_sql(
        "SELECT date_id, full_date FROM dim_date",
        conn
    )

# Map dimension IDs
df = df.merge(cities, on="city_name", how="left")
df = df.merge(dates, left_on="date", right_on="full_date", how="left")

# Prepare fact table columns
df = df[[
    "city_id",
    "date_id",
    "temperature_max",
    "temperature_min",
    "temperature_mean",
    "precipitation_sum",
    "wind_speed_max"
]]

# Load into PostgreSQL using staging and upsert
with engine.begin() as conn:

    conn.execute(text("""
        CREATE TEMP TABLE weather_staging
        (LIKE fact_weather_daily INCLUDING DEFAULTS)
        ON COMMIT DROP;
    """))

    df.to_sql(
        "weather_staging",
        conn,
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1000
    )

    conn.execute(text("""
        INSERT INTO fact_weather_daily (
            city_id,
            date_id,
            temperature_max,
            temperature_min,
            temperature_mean,
            precipitation_sum,
            wind_speed_max
        )
        SELECT
            city_id,
            date_id,
            temperature_max,
            temperature_min,
            temperature_mean,
            precipitation_sum,
            wind_speed_max
        FROM weather_staging
        ON CONFLICT (city_id, date_id)
        DO UPDATE SET
            temperature_max = EXCLUDED.temperature_max,
            temperature_min = EXCLUDED.temperature_min,
            temperature_mean = EXCLUDED.temperature_mean,
            precipitation_sum = EXCLUDED.precipitation_sum,
            wind_speed_max = EXCLUDED.wind_speed_max;
    """))

print("Weather data loaded successfully!")
print("Records processed:", len(df))

engine.dispose()
