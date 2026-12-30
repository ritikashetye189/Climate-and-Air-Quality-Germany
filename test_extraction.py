
from src.extract.openmeteo_client import OpenMeteoClient
from src.cities import CITIES

# Initialize API client
client = OpenMeteoClient()

# Select Berlin
berlin = CITIES[0]

print("Testing weather extraction...")

weather_data = client.fetch_weather(
    berlin,
    "2022-08-01",
    "2022-08-03"
)

print("Weather extraction successful!")
print("Weather dates:", len(weather_data["daily"]["time"]))

print("\nTesting air quality extraction...")

air_data = client.fetch_air_quality(
    berlin,
    "2022-08-01",
    "2022-08-03"
)

print("Air quality extraction successful!")
print("Air quality hourly records:", len(air_data["hourly"]["time"]))

print("\nBoth extraction functions are working!")
