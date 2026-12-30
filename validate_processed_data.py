
import pandas as pd
from pathlib import Path

DATA_FOLDER = Path("data/processed")

weather = pd.read_csv(DATA_FOLDER / "weather_daily.csv")
hourly_air = pd.read_csv(DATA_FOLDER / "air_quality_hourly.csv")
daily_air = pd.read_csv(DATA_FOLDER / "air_quality_daily.csv")

datasets = {
    "Weather Daily": (weather, "date", "city_name"),
    "Air Quality Hourly": (hourly_air, "timestamp", "city_name"),
    "Air Quality Daily": (daily_air, "date", "city_name")
}

print("=" * 60)
print("PROCESSED DATA VALIDATION")
print("=" * 60)

for name, (df, date_column, city_column) in datasets.items():

    print(f"\n{name}")
    print("-" * 40)

    df[date_column] = pd.to_datetime(df[date_column], utc=True)

    print("Rows:", len(df))
    print("Unique cities:", df[city_column].nunique())
    print("Date range:", df[date_column].min(), "to", df[date_column].max())

    print(
        "Duplicate city/time records:",
        df.duplicated([city_column, date_column]).sum()
    )

    print("Missing values by column:")
    print(df.isnull().sum().to_string())

    print("All 16 cities present:", df[city_column].nunique() == 16)

print("\n" + "=" * 60)
print("VALIDATION FINISHED")
print("=" * 60)
