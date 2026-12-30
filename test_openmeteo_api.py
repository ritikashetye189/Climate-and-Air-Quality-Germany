
import requests
import json
import time
from pathlib import Path

# Test location: Berlin, Germany
latitude = 52.5200
longitude = 13.4050

start_date = "2022-08-01"
end_date = "2022-08-03"

# Folder to save original API responses
raw_folder = Path("data/raw/openmeteo")
raw_folder.mkdir(parents=True, exist_ok=True)

# API 1: Historical Weather
weather_url = "https://archive-api.open-meteo.com/v1/archive"

weather_params = {
    "latitude": latitude,
    "longitude": longitude,
    "start_date": start_date,
    "end_date": end_date,
    "daily": [
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_sum",
        "wind_speed_10m_max"
    ],
    "timezone": "UTC"
}

print("Testing Historical Weather API...")

weather_response = requests.get(
    weather_url,
    params=weather_params,
    timeout=60
)

weather_response.raise_for_status()

with open(raw_folder / "test_berlin_weather.json", "w", encoding="utf-8") as file:
    json.dump(weather_response.json(), file, indent=4)

print("Weather API: SUCCESS")
print("Weather data saved successfully.")

# Wait between API requests
time.sleep(1)

# API 2: Historical Air Quality
air_url = "https://air-quality-api.open-meteo.com/v1/air-quality"

air_params = {
    "latitude": latitude,
    "longitude": longitude,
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

print("\nTesting Historical Air Quality API...")

air_response = requests.get(
    air_url,
    params=air_params,
    timeout=60
)

air_response.raise_for_status()

with open(raw_folder / "test_berlin_air_quality.json", "w", encoding="utf-8") as file:
    json.dump(air_response.json(), file, indent=4)

print("Air Quality API: SUCCESS")
print("Air quality data saved successfully.")

print("\nBoth API tests completed!")

print("\nWeather fields:")
print(weather_response.json().keys())

print("\nAir quality fields:")
print(air_response.json().keys())

print("\nNumber of hourly air quality records:",
      len(air_response.json().get("hourly", {}).get("time", [])))
