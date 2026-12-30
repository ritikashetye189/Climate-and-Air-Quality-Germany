
import os
import io
import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv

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

print("Reading hourly air-quality CSV...")

df = pd.read_csv(
    "data/processed/air_quality_hourly.csv",
    parse_dates=["timestamp"]
)

df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
df["date"] = df["timestamp"].dt.date

print("Loading dimension IDs...")

with engine.connect() as conn:
    cities = pd.read_sql(
        text("SELECT city_id, city_name FROM dim_city"),
        conn
    )

    dates = pd.read_sql(
        text("SELECT date_id, full_date FROM dim_date"),
        conn
    )

df = df.merge(cities, on="city_name", how="left")
df = df.merge(
    dates,
    left_on="date",
    right_on="full_date",
    how="left"
)

df = df[[
    "city_id",
    "date_id",
    "timestamp",
    "pm10",
    "pm2_5",
    "nitrogen_dioxide",
    "ozone"
]]

if df[["city_id", "date_id"]].isna().any().any():
    raise ValueError("Some city or date IDs could not be mapped.")

print("Records ready:", len(df))

# Bulk load through psycopg2 COPY
raw_conn = engine.raw_connection()

try:
    buffer = io.StringIO()

    df.to_csv(
        buffer,
        index=False,
        header=False,
        na_rep="\\N"
    )

    buffer.seek(0)

    with raw_conn.cursor() as cursor:

        cursor.execute("""
            CREATE TEMP TABLE air_hourly_staging (
                city_id INTEGER,
                date_id INTEGER,
                timestamp_utc TIMESTAMPTZ,
                pm10 NUMERIC(12,4),
                pm2_5 NUMERIC(12,4),
                nitrogen_dioxide NUMERIC(12,4),
                ozone NUMERIC(12,4)
            ) ON COMMIT DROP;
        """)

        cursor.copy_expert(
            """
            COPY air_hourly_staging (
                city_id,
                date_id,
                timestamp_utc,
                pm10,
                pm2_5,
                nitrogen_dioxide,
                ozone
            )
            FROM STDIN WITH (FORMAT CSV, NULL '\\N')
            """,
            buffer
        )

        cursor.execute("""
            INSERT INTO fact_air_hourly (
                city_id,
                date_id,
                timestamp_utc,
                pm10,
                pm2_5,
                nitrogen_dioxide,
                ozone
            )
            SELECT
                city_id,
                date_id,
                timestamp_utc,
                pm10,
                pm2_5,
                nitrogen_dioxide,
                ozone
            FROM air_hourly_staging
            ON CONFLICT (city_id, timestamp_utc)
            DO UPDATE SET
                date_id = EXCLUDED.date_id,
                pm10 = EXCLUDED.pm10,
                pm2_5 = EXCLUDED.pm2_5,
                nitrogen_dioxide = EXCLUDED.nitrogen_dioxide,
                ozone = EXCLUDED.ozone;
        """)

    raw_conn.commit()

    print("Hourly air-quality data loaded successfully!")
    print("Records processed:", len(df))

except Exception:
    raw_conn.rollback()
    raise

finally:
    raw_conn.close()
    engine.dispose()
