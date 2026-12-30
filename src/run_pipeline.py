
import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SCRIPTS = [
    ("Weather Transformation", "src/transform/weather_transform.py"),
    ("Hourly Air Quality Transformation", "src/transform/air_quality_transform.py"),
    ("Daily Air Quality Transformation", "src/transform/air_quality_daily.py"),
    ("Weather Data Loading", "src/load/load_weather.py"),
    ("Hourly Air Quality Loading", "src/load/load_air_hourly.py"),
    ("Daily Air Quality Loading", "src/load/load_air_daily.py"),
    ("Data Quality Checks", "src/quality/run_data_quality.py"),
]


def run_pipeline():

    print("=" * 65)
    print("CLIMATE AND AIR QUALITY GERMANY - ETL PIPELINE")
    print("=" * 65)

    start_time = datetime.now()

    # Make project root available to Python imports
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_ROOT)

    for step, script in SCRIPTS:

        print(f"\nSTARTING: {step}")
        print("-" * 65)

        script_path = PROJECT_ROOT / script

        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=PROJECT_ROOT,
            env=env
        )

        if result.returncode != 0:
            print(f"\nPIPELINE FAILED AT: {step}")
            sys.exit(result.returncode)

        print(f"COMPLETED: {step}")

    end_time = datetime.now()

    print("\n" + "=" * 65)
    print("ETL PIPELINE COMPLETED SUCCESSFULLY!")
    print("Start:", start_time)
    print("End:", end_time)
    print("Duration:", end_time - start_time)
    print("=" * 65)


if __name__ == "__main__":
    run_pipeline()
