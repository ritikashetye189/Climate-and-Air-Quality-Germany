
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

print("Reading daily air-quality CSV...")

df = pd.read_csv("data/processed/air_quality_daily.csv")

df["date"] = pd.to_datetime(df["date"]).dt.date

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

if df[["city_id", "date_id"]].isna().any().any():
    raise ValueError("Some city or date IDs could not be mapped.")

df = df[[
    "city_id",
    "date_id",
    "pm10_mean",
    "pm10_count",
    "pm2_5_mean",
    "pm2_5_count",
    "nitrogen_dioxide_mean",
    "nitrogen_dioxide_count",
    "ozone_max_8h_mean"
]]

print("Records ready:", len(df))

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
            CREATE TEMP TABLE air_daily_staging (
                city_id INTEGER,
                date_id INTEGER,
                pm10_mean NUMERIC(12,4),
                pm10_count INTEGER,
                pm2_5_mean NUMERIC(12,4),
                pm2_5_count INTEGER,
                nitrogen_dioxide_mean NUMERIC(12,4),
                nitrogen_dioxide_count INTEGER,
                ozone_max_8h_mean NUMERIC(12,4)
            ) ON COMMIT DROP;
        """)

        cursor.copy_expert(
            """
            COPY air_daily_staging (
                city_id,
                date_id,
                pm10_mean,
                pm10_count,
                pm2_5_mean,
                pm2_5_count,
                nitrogen_dioxide_mean,
                nitrogen_dioxide_count,
                ozone_max_8h_mean
            )
            FROM STDIN WITH (FORMAT CSV, NULL '\\N')
            """,
            buffer
        )

        cursor.execute("""
            INSERT INTO fact_air_daily (
                city_id,
                date_id,
                pm10_mean,
                pm10_count,
                pm2_5_mean,
                pm2_5_count,
                nitrogen_dioxide_mean,
                nitrogen_dioxide_count,
                ozone_max_8h_mean
            )
            SELECT
                city_id,
                date_id,
                pm10_mean,
                pm10_count,
                pm2_5_mean,
                pm2_5_count,
                nitrogen_dioxide_mean,
                nitrogen_dioxide_count,
                ozone_max_8h_mean
            FROM air_daily_staging
            ON CONFLICT (city_id, date_id)
            DO UPDATE SET
                pm10_mean = EXCLUDED.pm10_mean,
                pm10_count = EXCLUDED.pm10_count,
                pm2_5_mean = EXCLUDED.pm2_5_mean,
                pm2_5_count = EXCLUDED.pm2_5_count,
                nitrogen_dioxide_mean = EXCLUDED.nitrogen_dioxide_mean,
                nitrogen_dioxide_count = EXCLUDED.nitrogen_dioxide_count,
                ozone_max_8h_mean = EXCLUDED.ozone_max_8h_mean;
        """)

    raw_conn.commit()

    print("Daily air-quality data loaded successfully!")
    print("Records processed:", len(df))

except Exception:
    raw_conn.rollback()
    raise

finally:
    raw_conn.close()
    engine.dispose()
