
import requests
import time
import json
from pathlib import Path

url = "https://air-quality-api.open-meteo.com/v1/air-quality"

dates = [
    "2015-01-15",
    "2018-01-15",
    "2020-01-15",
    "2022-08-15",
    "2023-01-15",
    "2024-01-15",
    "2025-01-15"
]

raw_folder = Path("data/raw/openmeteo")
raw_folder.mkdir(parents=True, exist_ok=True)

for date in dates:

    print(f"\nChecking date: {date}")

    params = {
        "latitude": 52.5200,
        "longitude": 13.4050,
        "start_date": date,
        "end_date": date,
        "hourly": [
            "pm10",
            "pm2_5",
            "nitrogen_dioxide",
            "ozone"
        ],
        "timezone": "UTC"
    }

    try:
        response = requests.get(url, params=params, timeout=60)
        response.raise_for_status()

        data = response.json()

        # Save the original response
        filename = f"berlin_air_check_{date}.json"

        with open(raw_folder / filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        hourly = data.get("hourly", {})
        times = hourly.get("time", [])

        valid_records = sum(
            any(hourly.get(variable, [])[i] is not None
                for variable in ["pm10", "pm2_5", "nitrogen_dioxide", "ozone"]
                if i < len(hourly.get(variable, [])))
            for i in range(len(times))
        )

        print("Returned hourly records:", len(times))
        print("Records with at least one pollutant:", valid_records)

    except Exception as error:
        print("Request failed:", error)

    time.sleep(1)

print("\nHistorical availability check completed!")
