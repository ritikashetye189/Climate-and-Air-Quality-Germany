
import argparse
import csv
import time
from pathlib import Path
from datetime import date

from src.cities import CITIES
from src.extract.openmeteo_client import OpenMeteoClient


def generate_date_chunks(start_year=2015, end_year=2025):

    chunks = []

    for year in range(start_year, end_year + 1):

        chunks.append((
            f"{year}-01-01",
            f"{year}-06-30"
        ))

        chunks.append((
            f"{year}-07-01",
            f"{year}-12-31"
        ))

    return chunks


def run_extraction(test_mode=False):

    client = OpenMeteoClient()

    # Test mode: one city and one half-year
    if test_mode:
        selected_cities = [CITIES[0]]
        chunks = [("2022-01-01", "2022-06-30")]
        print("RUNNING IN TEST MODE")

    else:
        selected_cities = CITIES
        chunks = generate_date_chunks(2015, 2025)
        print("RUNNING FULL HISTORICAL EXTRACTION")

    total_requests = len(selected_cities) * len(chunks) * 2

    print(f"Cities: {len(selected_cities)}")
    print(f"Date chunks per city: {len(chunks)}")
    print(f"Expected API requests: {total_requests}")

    failures = []

    for city_number, city in enumerate(selected_cities, start=1):

        print("\n" + "=" * 60)
        print(f"City {city_number}/{len(selected_cities)}: {city['city_name']}")
        print("=" * 60)

        for chunk_number, (start_date, end_date) in enumerate(chunks, start=1):

            print(
                f"\nChunk {chunk_number}/{len(chunks)}: "
                f"{start_date} to {end_date}"
            )

            # Extract weather
            try:
                client.fetch_weather(city, start_date, end_date)

            except Exception as error:
                print(f"Weather extraction failed: {error}")

                failures.append([
                    city["city_name"],
                    "weather",
                    start_date,
                    end_date,
                    str(error)
                ])

            # Extract air quality
            try:
                client.fetch_air_quality(city, start_date, end_date)

            except Exception as error:
                print(f"Air quality extraction failed: {error}")

                failures.append([
                    city["city_name"],
                    "air_quality",
                    start_date,
                    end_date,
                    str(error)
                ])

    # Save failure report
    report_path = Path("data/processed/extraction_failures.csv")
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with open(report_path, "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow([
            "city",
            "dataset",
            "start_date",
            "end_date",
            "error"
        ])

        writer.writerows(failures)

    print("\n" + "=" * 60)
    print("EXTRACTION FINISHED")
    print("=" * 60)

    print("Expected API requests:", total_requests)
    print("Failed requests:", len(failures))
    print("Failure report:", report_path)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--test",
        action="store_true",
        help="Run a small test for Berlin only"
    )

    args = parser.parse_args()

    run_extraction(test_mode=args.test)
