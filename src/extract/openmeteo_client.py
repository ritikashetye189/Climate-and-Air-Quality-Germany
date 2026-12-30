
import requests
import json
import time
from pathlib import Path


class OpenMeteoClient:

    def __init__(self, raw_folder="data/raw/openmeteo"):
        self.raw_folder = Path(raw_folder)
        self.raw_folder.mkdir(parents=True, exist_ok=True)

        self.session = requests.Session()

    def fetch_data(self, url, params, filename):

        file_path = self.raw_folder / filename

        # Retry requests when rate limited or temporarily unavailable
        for attempt in range(5):

            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=120
                )

                if response.status_code == 429:
                    wait_time = 10 * (attempt + 1)
                    print(f"Rate limited. Waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue

                response.raise_for_status()

                # Save original API response before parsing
                with open(file_path, "w", encoding="utf-8") as file:
                    json.dump(response.json(), file, indent=4)

                print(f"Saved: {filename}")

                # Respect API request interval
                time.sleep(1)

                return response.json()

            except requests.exceptions.RequestException as error:

                wait_time = 5 * (attempt + 1)

                print(f"Request failed: {error}")
                print(f"Retrying in {wait_time} seconds...")

                time.sleep(wait_time)

        raise Exception(f"Failed to download {filename} after 5 attempts")

    def fetch_weather(self, city, start_date, end_date):

        url = "https://archive-api.open-meteo.com/v1/archive"

        params = {
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "start_date": start_date,
            "end_date": end_date,
            "daily": [
                "temperature_2m_max",
                "temperature_2m_min",
                "temperature_2m_mean",
                "precipitation_sum",
                "wind_speed_10m_max"
            ],
            "timezone": "UTC"
        }

        filename = (
            f"{city['city_name'].lower()}_weather_"
            f"{start_date}_{end_date}.json"
        )

        return self.fetch_data(url, params, filename)

    def fetch_air_quality(self, city, start_date, end_date):

        url = "https://air-quality-api.open-meteo.com/v1/air-quality"

        params = {
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "start_date": start_date,
            "end_date": end_date,
            "hourly": [
                "pm10",
                "pm2_5",
                "nitrogen_dioxide",
                "ozone"
            ],
            "timezone": "UTC"
        }

        filename = (
            f"{city['city_name'].lower()}_air_quality_"
            f"{start_date}_{end_date}.json"
        )

        return self.fetch_data(url, params, filename)
