
import json
from pathlib import Path

import pandas as pd

from src.cities import CITIES


RAW_FOLDER = Path("data/raw/openmeteo")
PROCESSED_FOLDER = Path("data/processed")


def transform_air_quality():

    PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)

    city_lookup = {
        city["city_name"].lower(): city
        for city in CITIES
    }

    all_records = []

    air_files = list(RAW_FOLDER.glob("*_air_quality_*.json"))

    print(f"Air quality files found: {len(air_files)}")

    for file_path in air_files:

        filename = file_path.name

        city = None

        for city_name, city_info in city_lookup.items():

            if filename.startswith(city_name + "_air_quality_"):
                city = city_info
                break

        if city is None:
            print(f"Skipping unknown file: {filename}")
            continue

        try:

            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            hourly = data.get("hourly", {})

            times = hourly.get("time", [])

            for i, record_time in enumerate(times):

                all_records.append({
                    "city_name": city["city_name"],
                    "state_name": city["state_name"],
                    "timestamp": record_time,
                    "pm10": hourly["pm10"][i],
                    "pm2_5": hourly["pm2_5"][i],
                    "nitrogen_dioxide": hourly["nitrogen_dioxide"][i],
                    "ozone": hourly["ozone"][i]
                })

        except Exception as error:

            print(f"Error processing {filename}: {error}")

    df = pd.DataFrame(all_records)

    if df.empty:
        raise ValueError("No air quality records were extracted.")

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

    # Remove duplicate city/timestamp combinations
    df = df.drop_duplicates(
        subset=["city_name", "timestamp"],
        keep="last"
    )

    df = df.sort_values(["city_name", "timestamp"])

    output_file = PROCESSED_FOLDER / "air_quality_hourly.csv"

    df.to_csv(output_file, index=False)

    print("\nAir quality transformation completed!")
    print("Total hourly records:", len(df))
    print("Unique cities:", df["city_name"].nunique())
    print("Output file:", output_file)

    return df


if __name__ == "__main__":
    transform_air_quality()
