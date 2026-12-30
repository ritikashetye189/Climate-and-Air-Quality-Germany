
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# --------------------------------------------------
# 1. DATABASE CONNECTION
# --------------------------------------------------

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

# --------------------------------------------------
# 2. DATA QUALITY RULES
# Each query returns the number of failed records.
# --------------------------------------------------

quality_rules = {

    "Weather: Missing measurements": """
        SELECT COUNT(*)
        FROM fact_weather_daily
        WHERE temperature_max IS NULL
           OR temperature_min IS NULL
           OR temperature_mean IS NULL
           OR precipitation_sum IS NULL
           OR wind_speed_max IS NULL
    """,

    "Weather: Negative precipitation": """
        SELECT COUNT(*)
        FROM fact_weather_daily
        WHERE precipitation_sum < 0
    """,

    "Weather: Negative wind speed": """
        SELECT COUNT(*)
        FROM fact_weather_daily
        WHERE wind_speed_max < 0
    """,

    "Weather: Maximum temperature below minimum": """
        SELECT COUNT(*)
        FROM fact_weather_daily
        WHERE temperature_max < temperature_min
    """,

    "Weather: Temperature outside valid range": """
        SELECT COUNT(*)
        FROM fact_weather_daily
        WHERE temperature_max NOT BETWEEN -60 AND 60
           OR temperature_min NOT BETWEEN -60 AND 60
    """,

    "Hourly Air: Missing pollutant measurements": """
        SELECT COUNT(*)
        FROM fact_air_hourly
        WHERE pm10 IS NULL
           OR pm2_5 IS NULL
           OR nitrogen_dioxide IS NULL
           OR ozone IS NULL
    """,

    "Hourly Air: Duplicate city timestamps": """
        SELECT COUNT(*)
        FROM (
            SELECT city_id, timestamp_utc
            FROM fact_air_hourly
            GROUP BY city_id, timestamp_utc
            HAVING COUNT(*) > 1
        ) duplicates
    """,

    "Hourly Air: Incorrect date dimension mapping": """
        SELECT COUNT(*)
        FROM fact_air_hourly f
        JOIN dim_date d ON f.date_id = d.date_id
        WHERE d.full_date <>
              (f.timestamp_utc AT TIME ZONE 'UTC')::DATE
    """,

    "Daily Air: Invalid PM10 reading count": """
        SELECT COUNT(*)
        FROM fact_air_daily
        WHERE pm10_count NOT BETWEEN 0 AND 24
    """,

    "Daily Air: Invalid PM2.5 reading count": """
        SELECT COUNT(*)
        FROM fact_air_daily
        WHERE pm2_5_count NOT BETWEEN 0 AND 24
    """,

    "Daily Air: Invalid NO2 reading count": """
        SELECT COUNT(*)
        FROM fact_air_daily
        WHERE nitrogen_dioxide_count NOT BETWEEN 0 AND 24
    """,

    "Daily Air: PM10 mean violates 18-hour rule": """
        SELECT COUNT(*)
        FROM fact_air_daily
        WHERE (pm10_count < 18 AND pm10_mean IS NOT NULL)
           OR (pm10_count >= 18 AND pm10_mean IS NULL)
    """,

    "Daily Air: PM2.5 mean violates 18-hour rule": """
        SELECT COUNT(*)
        FROM fact_air_daily
        WHERE (pm2_5_count < 18 AND pm2_5_mean IS NOT NULL)
           OR (pm2_5_count >= 18 AND pm2_5_mean IS NULL)
    """,

    "Daily Air: NO2 mean violates 18-hour rule": """
        SELECT COUNT(*)
        FROM fact_air_daily
        WHERE (nitrogen_dioxide_count < 18
               AND nitrogen_dioxide_mean IS NOT NULL)
           OR (nitrogen_dioxide_count >= 18
               AND nitrogen_dioxide_mean IS NULL)
    """
}

# --------------------------------------------------
# 3. RUN DATA QUALITY CHECKS
# --------------------------------------------------

print("=" * 55)
print("CLIMATE AND AIR QUALITY - DATA QUALITY CHECKS")
print("=" * 55)

start_time = datetime.now(timezone.utc)

results = []

try:
    with engine.begin() as conn:

        # Create ETL run log entry
        run_id = conn.execute(
            text("""
                INSERT INTO etl_run_log (
                    pipeline_name,
                    start_time,
                    status,
                    records_processed
                )
                VALUES (
                    'Climate Air Quality Data Quality',
                    :start_time,
                    'RUNNING',
                    0
                )
                RETURNING run_id
            """),
            {"start_time": start_time}
        ).scalar_one()

        print(f"\nRun ID: {run_id}\n")

        # Execute every quality rule
        for rule_name, query in quality_rules.items():

            failed_records = conn.execute(
                text(query)
            ).scalar_one()

            status = "PASS" if failed_records == 0 else "FAIL"

            results.append({
                "rule_name": rule_name,
                "failed_records": failed_records,
                "status": status
            })

            print(
                f"{status:5} | "
                f"{rule_name} | "
                f"Failed records: {failed_records}"
            )

            # Save result in dq_results
            conn.execute(
                text("""
                    INSERT INTO dq_results (
                        run_id,
                        table_name,
                        rule_name,
                        failed_records,
                        status
                    )
                    VALUES (
                        :run_id,
                        :table_name,
                        :rule_name,
                        :failed_records,
                        :status
                    )
                """),
                {
                    "run_id": run_id,
                    "table_name": "Multiple tables",
                    "rule_name": rule_name,
                    "failed_records": failed_records,
                    "status": status
                }
            )

        # Update ETL run log
        passed = sum(
            result["status"] == "PASS"
            for result in results
        )

        failed = len(results) - passed

        overall_status = "SUCCESS" if failed == 0 else "COMPLETED_WITH_FAILURES"

        end_time = datetime.now(timezone.utc)

        conn.execute(
            text("""
                UPDATE etl_run_log
                SET end_time = :end_time,
                    status = :status,
                    records_processed = :records_processed
                WHERE run_id = :run_id
            """),
            {
                "end_time": end_time,
                "status": overall_status,
                "records_processed": len(results),
                "run_id": run_id
            }
        )

    print("\n" + "=" * 55)
    print("DATA QUALITY SUMMARY")
    print("=" * 55)
    print("Total rules:", len(results))
    print("Passed:", passed)
    print("Failed:", failed)
    print("Overall status:", overall_status)

except Exception as error:
    print("\nDATA QUALITY EXECUTION ERROR:", error)
    raise

finally:
    engine.dispose()
