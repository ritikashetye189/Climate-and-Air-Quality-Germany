
import pandas as pd
from pathlib import Path


INPUT_FILE = Path("data/processed/air_quality_hourly.csv")
OUTPUT_FILE = Path("data/processed/air_quality_daily.csv")


def aggregate_daily_air_quality():

    print("Loading hourly air-quality data...")

    df = pd.read_csv(INPUT_FILE, parse_dates=["timestamp"])

    df = df.sort_values(["city_name", "timestamp"]).copy()

    # Extract UTC calendar date
    df["date"] = df["timestamp"].dt.date

    pollutants = ["pm10", "pm2_5", "nitrogen_dioxide"]

    # Calculate daily means only when at least 18 valid hours exist
    daily = (
        df.groupby(["city_name", "state_name", "date"])[pollutants]
        .agg(["mean", "count"])
    )

    daily.columns = [
        f"{pollutant}_{stat}"
        for pollutant, stat in daily.columns
    ]

    for pollutant in pollutants:

        mean_column = f"{pollutant}_mean"
        count_column = f"{pollutant}_count"

        daily.loc[
            daily[count_column] < 18,
            mean_column
        ] = pd.NA

    # Calculate rolling 8-hour ozone means separately for each city.
    # All 8 hourly values must be present.
    df["ozone_8h_mean"] = (
        df.groupby("city_name")["ozone"]
        .transform(
            lambda series: series.rolling(
                window=8,
                min_periods=8
            ).mean()
        )
    )

    # Maximum rolling 8-hour ozone mean per city and day
    ozone_daily = (
        df.groupby(["city_name", "date"])["ozone_8h_mean"]
        .max()
        .rename("ozone_max_8h_mean")
    )

    daily = daily.join(ozone_daily)

    daily = daily.reset_index()

    daily["date"] = pd.to_datetime(daily["date"])

    daily = daily.sort_values(["city_name", "date"])

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    daily.to_csv(OUTPUT_FILE, index=False)

    print("\nDaily air-quality aggregation completed!")

    print("Total daily records:", len(daily))
    print("Unique cities:", daily["city_name"].nunique())

    print("\nDaily pollutant availability:")

    for pollutant in pollutants:

        column = f"{pollutant}_mean"

        print(
            column,
            "available:",
            daily[column].notna().sum()
        )

    print(
        "Ozone 8-hour values available:",
        daily["ozone_max_8h_mean"].notna().sum()
    )

    print("\nOutput file:", OUTPUT_FILE)

    return daily


if __name__ == "__main__":
    aggregate_daily_air_quality()
