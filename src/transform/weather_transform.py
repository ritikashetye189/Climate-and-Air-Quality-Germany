
import json
from pathlib import Path

import pandas as pd

from src.cities import CITIES


RAW_FOLDER = Path("data/raw/openmeteo")
PROCESSED_FOLDER = Path("data/processed")


def transform_weather():

    PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)

    city_lookup = {
        city["city_name"].lower(): city
        for city in CITIES
    }

    all_records = []

    weather_files = list(RAW_FOLDER.glob("*_weather_*.json"))

    print(f"Weather files found: {len(weather_files)}")

    for file_path in weather_files:

        filename = file_path.name

        # Identify city from filename
        city = None

        for city_name, city_info in city_lookup.items():

            if filename.startswith(city_name + "_weather_"):
                city = city_info
                break

        if city is None:
            print(f"Skipping unknown file: {filename}")
            continue

        try:

            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            daily = data.get("daily", {})

            dates = daily.get("time", [])

            for i, record_date in enumerate(dates):

                all_records.append({
                    "city_name": city["city_name"],
                    "state_name": city["state_name"],
                    "date": record_date,
                    "temperature_max": daily["temperature_2m_max"][i],
                    "temperature_min": daily["temperature_2m_min"][i],
                    "temperature_mean": daily["temperature_2m_mean"][i],
                    "precipitation_sum": daily["precipitation_sum"][i],
                    "wind_speed_max": daily["wind_speed_10m_max"][i]
                })

        except Exception as error:

            print(f"Error processing {filename}: {error}")

    df = pd.DataFrame(all_records)

    if df.empty:
        raise ValueError("No weather records were extracted.")

    df["date"] = pd.to_datetime(df["date"])

    # Remove duplicate city/date combinations
    df = df.drop_duplicates(
        subset=["city_name", "date"],
        keep="last"
    )

    df = df.sort_values(["city_name", "date"])

    output_file = PROCESSED_FOLDER / "weather_daily.csv"

    df.to_csv(output_file, index=False)

    print("\nWeather transformation completed!")
    print("Total weather records:", len(df))
    print("Unique cities:", df["city_name"].nunique())
    print("Output file:", output_file)

    return df


if __name__ == "__main__":
    transform_weather()
