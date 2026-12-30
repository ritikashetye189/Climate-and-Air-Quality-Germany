
import os
import streamlit as st
import pandas as pd
import plotly.express as px

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Climate & Air Quality Germany",
    page_icon="🌍",
    layout="wide"
)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


def get_db_setting(key):
    """Use Streamlit Cloud secrets when available; otherwise use local .env."""
    try:
        value = st.secrets.get(key)
    except Exception:
        value = None

    if value not in (None, ""):
        return value

    return os.getenv(key)


DB_USER = get_db_setting("DB_USER")
DB_PASSWORD = get_db_setting("DB_PASSWORD")
DB_HOST = get_db_setting("DB_HOST")
DB_PORT = get_db_setting("DB_PORT") or "5432"
DB_NAME = get_db_setting("DB_NAME")

# Supabase requires SSL. Keep local PostgreSQL connections unchanged.
DB_QUERY = (
    {"sslmode": "require"}
    if DB_HOST and "supabase" in DB_HOST.lower()
    else {}
)

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=DB_NAME,
    query=DB_QUERY
)


@st.cache_resource
def get_engine():
    return create_engine(DB_URL, pool_pre_ping=True)


engine = get_engine()


@st.cache_data(ttl=600)
def load_data(query):
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn)


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("🌍 Climate Intelligence")

st.sidebar.markdown(
    "### Germany Weather & Air Quality"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Heatwave Calendar",
        "Warming Stripes",
        "City Comparison",
        "Air Quality",
        "Weather vs Pollution",
        "Data Health"
    ]
)


# ==================================================
# 1. OVERVIEW PAGE
# ==================================================

if page == "Overview":

    st.title("🌍 Climate & Air Quality Germany")

    st.markdown(
        "### Historical Climate and Pollution Analysis (2015–2025)"
    )

    st.markdown(
        "Explore weather patterns, temperature trends and "
        "air-quality conditions across 16 German state capitals."
    )

    summary = load_data("""
        SELECT
            COUNT(*) AS total_weather_records,
            COUNT(DISTINCT city_id) AS total_cities,
            ROUND(AVG(temperature_mean)::NUMERIC, 2)
                AS avg_temperature,
            ROUND(AVG(precipitation_sum)::NUMERIC, 2)
                AS avg_precipitation
        FROM fact_weather_daily
    """)

    air_summary = load_data("""
        SELECT
            ROUND(AVG(pm2_5_mean)::NUMERIC, 2) AS avg_pm25,
            ROUND(AVG(pm10_mean)::NUMERIC, 2) AS avg_pm10,
            ROUND(AVG(nitrogen_dioxide_mean)::NUMERIC, 2)
                AS avg_no2
        FROM fact_air_daily
    """)

    weather = summary.iloc[0]
    air = air_summary.iloc[0]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Cities Analysed",
        int(weather["total_cities"])
    )

    col2.metric(
        "Weather Records",
        f"{int(weather['total_weather_records']):,}"
    )

    col3.metric(
        "Average Temperature",
        f"{weather['avg_temperature']} °C"
    )

    col4.metric(
        "Average PM2.5",
        f"{air['avg_pm25']} µg/m³"
    )

    st.divider()

    st.subheader("Air Quality Indicators")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Average PM10",
        f"{air['avg_pm10']} µg/m³"
    )

    col2.metric(
        "Average NO₂",
        f"{air['avg_no2']} µg/m³"
    )

    col3.metric(
        "Average Precipitation",
        f"{weather['avg_precipitation']} mm"
    )

    st.divider()

    st.subheader("Yearly Average Temperature Trend")

    yearly_temperature = load_data("""
        SELECT
            d.year,
            ROUND(AVG(w.temperature_mean)::NUMERIC, 2)
                AS avg_temperature
        FROM fact_weather_daily w
        JOIN dim_date d ON w.date_id = d.date_id
        GROUP BY d.year
        ORDER BY d.year
    """)

    fig = px.line(
        yearly_temperature,
        x="year",
        y="avg_temperature",
        markers=True,
        title="Average Annual Temperature Across 16 German Cities",
        labels={
            "year": "Year",
            "avg_temperature": "Temperature (°C)"
        }
    )

    fig.update_layout(
        template="plotly_white",
        hovermode="x unified"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.subheader("Average Temperature by City")

    city_temperature = load_data("""
        SELECT
            c.city_name,
            ROUND(AVG(w.temperature_mean)::NUMERIC, 2)
                AS avg_temperature
        FROM fact_weather_daily w
        JOIN dim_city c ON w.city_id = c.city_id
        GROUP BY c.city_name
        ORDER BY avg_temperature DESC
    """)

    fig2 = px.bar(
        city_temperature,
        x="city_name",
        y="avg_temperature",
        color="avg_temperature",
        title="Average Temperature by German City",
        labels={
            "city_name": "City",
            "avg_temperature": "Temperature (°C)"
        }
    )

    fig2.update_layout(
        template="plotly_white",
        xaxis_tickangle=-45
    )

    st.plotly_chart(fig2, use_container_width=True)

    st.divider()

    st.caption(
        "Data Source: Open-Meteo Historical Weather and Air Quality APIs | "
        "Coverage: 2015–2025 | 16 German State Capitals"
    )


# ==================================================
# 2. HEATWAVE CALENDAR PAGE
# ==================================================

elif page == "Heatwave Calendar":

    st.title("🔥 Heatwave Calendar")

    st.markdown(
        "### Historical Heatwave Analysis Across Germany (2015–2025)"
    )

    st.write(
        "Identify prolonged periods of extreme temperatures "
        "across 16 German state capitals."
    )

    heatwave_days = load_data("""
        WITH hot_days AS (
            SELECT
                w.city_id,
                c.city_name,
                d.full_date,
                d.year,
                d.month,
                d.day_of_month,
                w.temperature_max,

                ROW_NUMBER() OVER (
                    PARTITION BY w.city_id
                    ORDER BY d.full_date
                ) AS row_num

            FROM fact_weather_daily w

            JOIN dim_date d
                ON w.date_id = d.date_id

            JOIN dim_city c
                ON w.city_id = c.city_id

            WHERE w.temperature_max >= 30
        ),

        grouped_days AS (
            SELECT *,
                full_date - row_num::INTEGER AS streak_group
            FROM hot_days
        ),

        qualifying_streaks AS (
            SELECT
                city_id,
                streak_group
            FROM grouped_days
            GROUP BY city_id, streak_group
            HAVING COUNT(*) >= 3
        )

        SELECT
            g.city_id,
            g.city_name,
            g.full_date,
            g.year,
            g.month,
            g.day_of_month,
            g.temperature_max,
            g.streak_group

        FROM grouped_days g

        JOIN qualifying_streaks q
            ON g.city_id = q.city_id
            AND g.streak_group = q.streak_group

        ORDER BY g.full_date
    """)

    hottest_day = load_data("""
        SELECT
            c.city_name,
            d.full_date,
            w.temperature_max

        FROM fact_weather_daily w

        JOIN dim_date d
            ON w.date_id = d.date_id

        JOIN dim_city c
            ON w.city_id = c.city_id

        WHERE w.temperature_max IS NOT NULL

        ORDER BY w.temperature_max DESC

        LIMIT 1
    """)

    if heatwave_days.empty:

        st.warning(
            "No qualifying heatwave events were found "
            "in the available dataset."
        )

    else:

        total_heatwave_days = len(heatwave_days)

        total_heatwave_events = (
            heatwave_days[
                ["city_id", "streak_group"]
            ].drop_duplicates().shape[0]
        )

        hottest_temperature = hottest_day.iloc[0]

        st.subheader("Heatwave Summary")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Heatwave Days",
            f"{total_heatwave_days:,}"
        )

        col2.metric(
            "Total Heatwave Events",
            f"{total_heatwave_events:,}"
        )

        col3.metric(
            "Hottest Recorded Temperature",
            f"{hottest_temperature['temperature_max']:.1f} °C"
        )

        col4.metric(
            "Hottest City",
            hottest_temperature["city_name"]
        )

        st.caption(
            f"Hottest recorded day: "
            f"{hottest_temperature['full_date']}"
        )

        st.divider()

        st.subheader("Yearly Heatwave Trend")

        yearly_heatwaves = (
            heatwave_days.groupby("year")
            .agg(
                heatwave_days=("full_date", "count")
            )
            .reset_index()
        )

        fig1 = px.bar(
            yearly_heatwaves,
            x="year",
            y="heatwave_days",
            color="heatwave_days",
            title="Number of Heatwave Days by Year",
            labels={
                "year": "Year",
                "heatwave_days": "Heatwave Days"
            },
            text_auto=True
        )

        fig1.update_layout(
            template="plotly_white",
            xaxis=dict(dtick=1)
        )

        st.plotly_chart(
            fig1,
            use_container_width=True
        )

        st.divider()

        st.subheader("City-wise Heatwave Comparison")

        city_heatwaves = (
            heatwave_days.groupby("city_name")
            .agg(
                heatwave_days=("full_date", "count")
            )
            .reset_index()
            .sort_values(
                "heatwave_days",
                ascending=False
            )
        )

        fig2 = px.bar(
            city_heatwaves,
            x="city_name",
            y="heatwave_days",
            color="heatwave_days",
            title="Heatwave Days Across German Cities",
            labels={
                "city_name": "German City",
                "heatwave_days": "Heatwave Days"
            },
            text_auto=True
        )

        fig2.update_layout(
            template="plotly_white",
            xaxis_tickangle=-45
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

        st.divider()

        st.subheader("Interactive Heatwave Calendar")

        col1, col2 = st.columns(2)

        available_years = sorted(
            heatwave_days["year"].unique().tolist()
        )

        with col1:

            selected_year = st.selectbox(
                "Select Year",
                available_years
            )

        with col2:

            city_options = [
                "All Cities"
            ] + sorted(
                heatwave_days["city_name"].unique().tolist()
            )

            selected_city = st.selectbox(
                "Select City",
                city_options
            )

        calendar_data = heatwave_days[
            heatwave_days["year"] == selected_year
        ].copy()

        if selected_city != "All Cities":

            calendar_data = calendar_data[
                calendar_data["city_name"] == selected_city
            ]

        if not calendar_data.empty:

            fig3 = px.scatter(
                calendar_data,
                x="full_date",
                y="city_name",
                color="temperature_max",
                color_continuous_scale="YlOrRd",
                hover_data=[
                    "temperature_max",
                    "year"
                ],
                title=f"Heatwave Calendar - {selected_year}",
                labels={
                    "full_date": "Date",
                    "city_name": "City",
                    "temperature_max": "Maximum Temperature (°C)"
                }
            )

            fig3.update_layout(
                template="plotly_white",
                xaxis_title="Date",
                yaxis_title="German City"
            )

            st.plotly_chart(
                fig3,
                use_container_width=True
            )

            st.caption(
                "Each point represents a qualifying heatwave day."
            )

            st.subheader("Monthly Heatwave Distribution")

            fig4 = px.density_heatmap(
                calendar_data,
                x="month",
                y="day_of_month",
                nbinsx=12,
                nbinsy=31,
                histfunc="count",
                color_continuous_scale="YlOrRd",
                title=f"Heatwave Day Distribution - {selected_year}",
                labels={
                    "month": "Month",
                    "day_of_month": "Day of Month",
                    "count": "Heatwave Days"
                }
            )

            fig4.update_layout(
                template="plotly_white",
                xaxis=dict(dtick=1),
                yaxis=dict(dtick=2)
            )

            st.plotly_chart(
                fig4,
                use_container_width=True
            )

        else:

            st.info(
                "No heatwave records available for this selection."
            )

        st.divider()

        st.subheader("Heatwave Records")

        display_data = calendar_data[
            [
                "city_name",
                "full_date",
                "temperature_max"
            ]
        ].copy()

        display_data.columns = [
            "City",
            "Date",
            "Maximum Temperature (°C)"
        ]

        st.dataframe(
            display_data,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Data Source: Open-Meteo Historical Weather API | "
            "Coverage: 2015–2025 | 16 German State Capitals"
        )


# ==================================================
# 3. WARMING STRIPES PAGE
# ==================================================

elif page == "Warming Stripes":

    st.title("🌡️ Warming Stripes")

    st.markdown(
        "### Visualizing Temperature Changes Across Germany (2015–2025)"
    )

    st.write(
        "Explore historical temperature patterns and "
        "annual temperature anomalies across German cities."
    )

    yearly_data = load_data("""
        SELECT
            c.city_name,
            d.year,
            ROUND(
                AVG(w.temperature_mean)::NUMERIC, 2
            ) AS avg_temperature

        FROM fact_weather_daily w

        JOIN dim_date d
            ON w.date_id = d.date_id

        JOIN dim_city c
            ON w.city_id = c.city_id

        GROUP BY
            c.city_name,
            d.year

        ORDER BY
            c.city_name,
            d.year
    """)

    selected_city = st.selectbox(
        "Select German City",
        sorted(yearly_data["city_name"].unique())
    )

    city_data = yearly_data[
        yearly_data["city_name"] == selected_city
    ].copy()

    city_data = city_data.sort_values("year")

    baseline_temperature = city_data[
        "avg_temperature"
    ].mean()

    city_data["temperature_anomaly"] = (
        city_data["avg_temperature"]
        - baseline_temperature
    )

    st.subheader(
        f"Climate Warming Stripes - {selected_city}"
    )

    fig = px.imshow(
        [city_data["temperature_anomaly"].tolist()],
        x=city_data["year"].astype(str).tolist(),
        y=["Temperature Anomaly"],
        color_continuous_scale="RdBu_r",
        color_continuous_midpoint=0,
        aspect="auto",
        labels={
            "x": "Year",
            "y": "",
            "color": "Temperature Anomaly (°C)"
        }
    )

    fig.update_layout(
        template="plotly_white",
        height=250,
        title="Annual Temperature Anomaly (2015–2025)"
    )

    fig.update_yaxes(showticklabels=False)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        "Blue indicates cooler-than-period-average years; "
        "red indicates warmer-than-period-average years. "
        "The reference is the selected city's 2015–2025 average."
    )

    st.divider()

    st.subheader("Temperature Summary")

    col1, col2, col3 = st.columns(3)

    warmest_year = city_data.loc[
        city_data["avg_temperature"].idxmax()
    ]

    coolest_year = city_data.loc[
        city_data["avg_temperature"].idxmin()
    ]

    col1.metric(
        "Period Average Temperature",
        f"{baseline_temperature:.2f} °C"
    )

    col2.metric(
        "Warmest Year",
        str(int(warmest_year["year"])),
        f"{warmest_year['avg_temperature']:.2f} °C"
    )

    col3.metric(
        "Coolest Year",
        str(int(coolest_year["year"])),
        f"{coolest_year['avg_temperature']:.2f} °C"
    )

    st.divider()

    st.subheader("Annual Temperature Trend")

    fig2 = px.line(
        city_data,
        x="year",
        y="avg_temperature",
        markers=True,
        title=f"Annual Average Temperature - {selected_city}",
        labels={
            "year": "Year",
            "avg_temperature": "Temperature (°C)"
        }
    )

    fig2.update_layout(
        template="plotly_white",
        xaxis=dict(dtick=1),
        hovermode="x unified"
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

    st.divider()

    st.subheader("Historical Temperature Data")

    display_data = city_data[
        [
            "year",
            "avg_temperature",
            "temperature_anomaly"
        ]
    ].copy()

    display_data.columns = [
        "Year",
        "Average Temperature (°C)",
        "Temperature Anomaly (°C)"
    ]

    st.dataframe(
        display_data.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Data Source: Open-Meteo Historical Weather API | "
        "Coverage: 2015–2025 | 16 German State Capitals"
    )


# ==================================================
# 4. CITY COMPARISON PAGE
# ==================================================

elif page == "City Comparison":

    st.title("🏙️ City Comparison")

    st.markdown(
        "### Comparing Climate Conditions Across 16 German Cities"
    )

    st.write(
        "Explore differences in temperature, precipitation "
        "and wind speed across German cities."
    )

    city_data = load_data("""
        SELECT
            c.city_name,

            ROUND(AVG(w.temperature_mean)::NUMERIC, 2)
                AS avg_temperature,

            ROUND(AVG(w.temperature_max)::NUMERIC, 2)
                AS avg_max_temperature,

            ROUND(AVG(w.temperature_min)::NUMERIC, 2)
                AS avg_min_temperature,

            ROUND(AVG(w.precipitation_sum)::NUMERIC, 2)
                AS avg_precipitation,

            ROUND(AVG(w.wind_speed_max)::NUMERIC, 2)
                AS avg_wind_speed

        FROM fact_weather_daily w

        JOIN dim_city c
            ON w.city_id = c.city_id

        GROUP BY c.city_name

        ORDER BY avg_temperature DESC
    """)

    warmest_city = city_data.iloc[0]

    coolest_city = city_data.sort_values(
        "avg_temperature"
    ).iloc[0]

    wettest_city = city_data.sort_values(
        "avg_precipitation",
        ascending=False
    ).iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Warmest City",
        warmest_city["city_name"],
        f"{warmest_city['avg_temperature']} °C"
    )

    col2.metric(
        "Coolest City",
        coolest_city["city_name"],
        f"{coolest_city['avg_temperature']} °C"
    )

    col3.metric(
        "Wettest City",
        wettest_city["city_name"],
        f"{wettest_city['avg_precipitation']} mm/day"
    )

    st.divider()

    st.subheader("Select Cities to Compare")

    selected_cities = st.multiselect(
        "Choose cities",
        sorted(city_data["city_name"].unique()),
        default=sorted(
            city_data["city_name"].unique()
        )[:5]
    )

    if selected_cities:

        comparison_data = city_data[
            city_data["city_name"].isin(selected_cities)
        ].copy()

        st.subheader("Average Temperature Comparison")

        fig1 = px.bar(
            comparison_data.sort_values(
                "avg_temperature",
                ascending=False
            ),
            x="city_name",
            y="avg_temperature",
            color="avg_temperature",
            color_continuous_scale="RdYlBu_r",
            text_auto=True,
            title="Average Temperature by City",
            labels={
                "city_name": "City",
                "avg_temperature": "Temperature (°C)"
            }
        )

        fig1.update_layout(
            template="plotly_white",
            xaxis_tickangle=-45
        )

        st.plotly_chart(
            fig1,
            use_container_width=True
        )

        st.divider()

        st.subheader("Average Daily Precipitation")

        fig2 = px.bar(
            comparison_data,
            x="city_name",
            y="avg_precipitation",
            color="avg_precipitation",
            text_auto=True,
            title="Average Daily Precipitation by City",
            labels={
                "city_name": "City",
                "avg_precipitation": "Precipitation (mm/day)"
            }
        )

        fig2.update_layout(
            template="plotly_white",
            xaxis_tickangle=-45
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

        st.divider()

        st.subheader("Average Maximum Wind Speed Comparison")

        fig3 = px.bar(
            comparison_data,
            x="city_name",
            y="avg_wind_speed",
            color="avg_wind_speed",
            text_auto=True,
            title="Average Maximum Wind Speed by City",
            labels={
                "city_name": "City",
                "avg_wind_speed": "Wind Speed (km/h)"
            }
        )

        fig3.update_layout(
            template="plotly_white",
            xaxis_tickangle=-45
        )

        st.plotly_chart(
            fig3,
            use_container_width=True
        )

        st.divider()

        st.subheader("Detailed City Comparison")

        display_data = comparison_data.rename(
            columns={
                "city_name": "City",
                "avg_temperature": "Average Temperature (°C)",
                "avg_max_temperature": "Average Maximum Temperature (°C)",
                "avg_min_temperature": "Average Minimum Temperature (°C)",
                "avg_precipitation": "Average Precipitation (mm/day)",
                "avg_wind_speed": "Maximum Wind Speed (km/h)"
            }
        )

        st.dataframe(
            display_data.round(2),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Please select at least one city to compare."
        )


# ==================================================
# 5. AIR QUALITY PAGE
# ==================================================

elif page == "Air Quality":

    st.title("🌫️ Air Quality Analysis")

    st.markdown(
        "Explore air pollution levels across 16 German cities "
        "using PM2.5, PM10, nitrogen dioxide and ozone indicators."
    )

    air_query = """
        SELECT
            c.city_name,
            d.year,
            d.month,
            a.pm2_5_mean,
            a.pm10_mean,
            a.nitrogen_dioxide_mean,
            a.ozone_max_8h_mean
        FROM fact_air_daily a
        JOIN dim_city c
            ON a.city_id = c.city_id
        JOIN dim_date d
            ON a.date_id = d.date_id
        ORDER BY d.year, d.month, c.city_name
    """

    air_data = load_data(air_query)

    if air_data.empty:

        st.warning("No air quality data available.")

    else:

        cities = sorted(
            air_data["city_name"].dropna().unique()
        )

        selected_cities = st.multiselect(
            "Select cities",
            options=cities,
            default=cities
        )

        filtered_air = air_data[
            air_data["city_name"].isin(selected_cities)
        ].copy()

        if filtered_air.empty:

            st.warning("Please select at least one city.")

        else:

            st.subheader("Average Pollutant Levels")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Average PM2.5",
                f"{filtered_air['pm2_5_mean'].mean():.2f} µg/m³"
            )

            col2.metric(
                "Average PM10",
                f"{filtered_air['pm10_mean'].mean():.2f} µg/m³"
            )

            col3.metric(
                "Average NO₂",
                f"{filtered_air['nitrogen_dioxide_mean'].mean():.2f} µg/m³"
            )

            col4.metric(
                "Average Ozone",
                f"{filtered_air['ozone_max_8h_mean'].mean():.2f} µg/m³"
            )

            st.divider()

            st.subheader("City-wise Pollution Comparison")

            pollutant = st.selectbox(
                "Choose pollutant",
                [
                    "PM2.5",
                    "PM10",
                    "Nitrogen Dioxide",
                    "Ozone"
                ]
            )

            pollutant_columns = {
                "PM2.5": "pm2_5_mean",
                "PM10": "pm10_mean",
                "Nitrogen Dioxide": "nitrogen_dioxide_mean",
                "Ozone": "ozone_max_8h_mean"
            }

            selected_column = pollutant_columns[pollutant]

            city_pollution = (
                filtered_air
                .groupby("city_name", as_index=False)[selected_column]
                .mean()
                .sort_values(selected_column, ascending=False)
            )

            fig_city = px.bar(
                city_pollution,
                x="city_name",
                y=selected_column,
                title=f"Average {pollutant} Levels by City",
                labels={
                    "city_name": "City",
                    selected_column: f"{pollutant} (µg/m³)"
                },
                color=selected_column,
                color_continuous_scale="Reds"
            )

            fig_city.update_layout(
                xaxis_title="City",
                yaxis_title=f"{pollutant} (µg/m³)",
                xaxis_tickangle=-45
            )

            st.plotly_chart(
                fig_city,
                use_container_width=True
            )

            st.divider()

            st.subheader("Yearly Air Quality Trends")

            yearly_data = (
                filtered_air
                .groupby("year", as_index=False)[
                    [
                        "pm2_5_mean",
                        "pm10_mean",
                        "nitrogen_dioxide_mean",
                        "ozone_max_8h_mean"
                    ]
                ]
                .mean()
            )

            trend_pollutant = st.selectbox(
                "Select pollutant for yearly trend",
                [
                    "PM2.5",
                    "PM10",
                    "Nitrogen Dioxide",
                    "Ozone"
                ],
                key="air_trend_pollutant"
            )

            trend_column = pollutant_columns[trend_pollutant]

            fig_trend = px.line(
                yearly_data,
                x="year",
                y=trend_column,
                markers=True,
                title=f"Yearly Trend of {trend_pollutant}",
                labels={
                    "year": "Year",
                    trend_column: f"{trend_pollutant} (µg/m³)"
                }
            )

            st.plotly_chart(
                fig_trend,
                use_container_width=True
            )

            st.divider()

            st.subheader("Air Quality Data Details")

            st.dataframe(
                filtered_air,
                use_container_width=True,
                hide_index=True
            )


# ==================================================
# 6. WEATHER VS POLLUTION PAGE
# ==================================================

elif page == "Weather vs Pollution":

    st.title("🌦️ Weather vs Pollution")

    st.markdown(
        "Explore the relationship between weather conditions "
        "and air pollution across German cities."
    )

    weather_pollution_query = """
        SELECT
            c.city_name,
            d.year,
            d.month,
            w.temperature_mean,
            w.precipitation_sum,
            w.wind_speed_max,
            a.pm2_5_mean,
            a.pm10_mean,
            a.nitrogen_dioxide_mean
        FROM fact_weather_daily w
        JOIN fact_air_daily a
            ON w.city_id = a.city_id
            AND w.date_id = a.date_id
        JOIN dim_city c
            ON w.city_id = c.city_id
        JOIN dim_date d
            ON w.date_id = d.date_id
        ORDER BY d.year, d.month, c.city_name
    """

    wp_data = load_data(weather_pollution_query)

    if wp_data.empty:

        st.warning(
            "No combined weather and pollution data available."
        )

    else:

        st.subheader("Explore City Data")

        cities = sorted(
            wp_data["city_name"].dropna().unique()
        )

        selected_cities = st.multiselect(
            "Select cities",
            options=cities,
            default=cities,
            key="wp_cities"
        )

        filtered_wp = wp_data[
            wp_data["city_name"].isin(selected_cities)
        ].copy()

        if filtered_wp.empty:

            st.warning("Please select at least one city.")

        else:

            st.subheader("Weather and Pollution Overview")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Average Temperature",
                f"{filtered_wp['temperature_mean'].mean():.2f} °C"
            )

            col2.metric(
                "Average PM2.5",
                f"{filtered_wp['pm2_5_mean'].mean():.2f} µg/m³"
            )

            col3.metric(
                "Average PM10",
                f"{filtered_wp['pm10_mean'].mean():.2f} µg/m³"
            )

            st.divider()

            st.subheader("Weather vs Air Pollution Relationship")

            col1, col2 = st.columns(2)

            with col1:

                weather_variable = st.selectbox(
                    "Select weather variable",
                    [
                        "Temperature",
                        "Precipitation",
                        "Wind Speed"
                    ]
                )

            with col2:

                pollution_variable = st.selectbox(
                    "Select pollution indicator",
                    [
                        "PM2.5",
                        "PM10",
                        "Nitrogen Dioxide"
                    ]
                )

            weather_columns = {
                "Temperature": "temperature_mean",
                "Precipitation": "precipitation_sum",
                "Wind Speed": "wind_speed_max"
            }

            pollution_columns = {
                "PM2.5": "pm2_5_mean",
                "PM10": "pm10_mean",
                "Nitrogen Dioxide": "nitrogen_dioxide_mean"
            }

            x_column = weather_columns[weather_variable]
            y_column = pollution_columns[pollution_variable]

            scatter_data = filtered_wp[
                [x_column, y_column, "city_name"]
            ].dropna()

            if len(scatter_data) >= 2:

                fig_scatter = px.scatter(
                    scatter_data,
                    x=x_column,
                    y=y_column,
                    color="city_name",
                    opacity=0.6,
                    title=(
                        f"{weather_variable} vs "
                        f"{pollution_variable}"
                    ),
                    labels={
                        x_column: weather_variable,
                        y_column: f"{pollution_variable} (µg/m³)"
                    }
                )

                st.plotly_chart(
                    fig_scatter,
                    use_container_width=True
                )

                correlation = scatter_data[x_column].corr(
                    scatter_data[y_column]
                )

                st.metric(
                    "Pearson Correlation",
                    f"{correlation:.3f}"
                )

                st.caption(
                    "Correlation ranges from -1 to +1. "
                    "It describes the strength and direction of a "
                    "linear association, not causation."
                )

            else:

                st.warning(
                    "Not enough valid observations to calculate "
                    "the relationship."
                )

            st.divider()

            st.subheader("Weather and Pollution Correlation Matrix")

            correlation_columns = [
                "temperature_mean",
                "precipitation_sum",
                "wind_speed_max",
                "pm2_5_mean",
                "pm10_mean",
                "nitrogen_dioxide_mean"
            ]

            correlation_data = filtered_wp[
                correlation_columns
            ].corr()

            correlation_data.index = [
                "Temperature",
                "Precipitation",
                "Wind Speed",
                "PM2.5",
                "PM10",
                "NO₂"
            ]

            correlation_data.columns = [
                "Temperature",
                "Precipitation",
                "Wind Speed",
                "PM2.5",
                "PM10",
                "NO₂"
            ]

            fig_corr = px.imshow(
                correlation_data,
                text_auto=".2f",
                aspect="auto",
                color_continuous_scale="RdBu_r",
                zmin=-1,
                zmax=1,
                title="Correlation Between Weather and Pollution"
            )

            st.plotly_chart(
                fig_corr,
                use_container_width=True
            )

            st.divider()

            st.subheader("Weather vs Pollution Data")

            st.dataframe(
                filtered_wp,
                use_container_width=True,
                hide_index=True
            )


# ==================================================
# 7. DATA HEALTH PAGE
# ==================================================

elif page == "Data Health":

    st.title("🧪 Data Health & Quality")

    st.markdown(
        "### Monitoring the Reliability of Climate and Air Quality Data"
    )

    st.write(
        "Review database coverage, missing values, duplicate records "
        "and overall data completeness."
    )

    # --------------------------------------------------
    # 1. WEATHER DATA SUMMARY
    # --------------------------------------------------

    weather_summary = load_data("""
        SELECT
            COUNT(*) AS total_records,
            COUNT(DISTINCT w.city_id) AS total_cities,
            COUNT(DISTINCT w.date_id) AS total_dates,
            MIN(d.full_date) AS start_date,
            MAX(d.full_date) AS end_date,
            COUNT(*) FILTER (
                WHERE w.temperature_mean IS NULL
            ) AS missing_temperature,
            COUNT(*) FILTER (
                WHERE w.precipitation_sum IS NULL
            ) AS missing_precipitation,
            COUNT(*) FILTER (
                WHERE w.wind_speed_max IS NULL
            ) AS missing_wind_speed
        FROM fact_weather_daily w
        JOIN dim_date d
            ON w.date_id = d.date_id
    """)

    # --------------------------------------------------
    # 2. AIR QUALITY DATA SUMMARY
    # --------------------------------------------------

    air_summary = load_data("""
        SELECT
            COUNT(*) AS total_records,
            COUNT(*) FILTER (
                WHERE pm2_5_mean IS NULL
            ) AS missing_pm25,
            COUNT(*) FILTER (
                WHERE pm10_mean IS NULL
            ) AS missing_pm10,
            COUNT(*) FILTER (
                WHERE nitrogen_dioxide_mean IS NULL
            ) AS missing_no2,
            COUNT(*) FILTER (
                WHERE ozone_max_8h_mean IS NULL
            ) AS missing_ozone
        FROM fact_air_daily
    """)

    weather = weather_summary.iloc[0]
    air = air_summary.iloc[0]

    # --------------------------------------------------
    # 3. OVERALL DATABASE METRICS
    # --------------------------------------------------

    st.subheader("Database Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Weather Records",
        f"{int(weather['total_records']):,}"
    )

    col2.metric(
        "Air Quality Records",
        f"{int(air['total_records']):,}"
    )

    col3.metric(
        "Cities Covered",
        int(weather["total_cities"])
    )

    col4.metric(
        "Date Coverage",
        f"{weather['start_date'].year}–{weather['end_date'].year}"
    )

    st.divider()

    # --------------------------------------------------
    # 4. MISSING VALUE ANALYSIS
    # --------------------------------------------------

    st.subheader("Missing Value Analysis")

    missing_data = pd.DataFrame({
        "Column": [
            "Temperature Mean",
            "Precipitation",
            "Maximum Wind Speed",
            "PM2.5",
            "PM10",
            "Nitrogen Dioxide",
            "Ozone"
        ],
        "Missing Values": [
            int(weather["missing_temperature"]),
            int(weather["missing_precipitation"]),
            int(weather["missing_wind_speed"]),
            int(air["missing_pm25"]),
            int(air["missing_pm10"]),
            int(air["missing_no2"]),
            int(air["missing_ozone"])
        ]
    })

    total_weather = int(weather["total_records"])
    total_air = int(air["total_records"])

    missing_data["Total Records"] = [
        total_weather,
        total_weather,
        total_weather,
        total_air,
        total_air,
        total_air,
        total_air
    ]

    missing_data["Missing Percentage"] = (
        missing_data["Missing Values"]
        / missing_data["Total Records"]
        * 100
    ).round(2)

    fig_missing = px.bar(
        missing_data,
        x="Column",
        y="Missing Percentage",
        color="Missing Percentage",
        title="Missing Values by Data Column (%)",
        text_auto=".2f",
        color_continuous_scale="Reds"
    )

    fig_missing.update_layout(
        template="plotly_white",
        xaxis_tickangle=-35,
        yaxis_title="Missing Values (%)"
    )

    st.plotly_chart(
        fig_missing,
        use_container_width=True
    )

    st.dataframe(
        missing_data,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------
    # 5. DUPLICATE RECORD CHECK
    # --------------------------------------------------

    st.subheader("Duplicate Record Check")

    duplicate_data = load_data("""
        SELECT
            'Weather' AS dataset,
            COUNT(*) - COUNT(
                DISTINCT (city_id, date_id)
            ) AS duplicate_records
        FROM fact_weather_daily

        UNION ALL

        SELECT
            'Air Quality' AS dataset,
            COUNT(*) - COUNT(
                DISTINCT (city_id, date_id)
            ) AS duplicate_records
        FROM fact_air_daily
    """)

    fig_duplicate = px.bar(
        duplicate_data,
        x="dataset",
        y="duplicate_records",
        color="dataset",
        text_auto=True,
        title="Duplicate City-Date Records"
    )

    fig_duplicate.update_layout(
        template="plotly_white",
        xaxis_title="Dataset",
        yaxis_title="Duplicate Records",
        showlegend=False
    )

    st.plotly_chart(
        fig_duplicate,
        use_container_width=True
    )

    st.dataframe(
        duplicate_data,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------
    # 6. CITY-WISE DATA COVERAGE
    # --------------------------------------------------

    st.subheader("City-wise Data Coverage")

    city_coverage = load_data("""
    WITH weather_coverage AS (
        SELECT
            city_id,
            COUNT(DISTINCT date_id) AS weather_days
        FROM fact_weather_daily
        GROUP BY city_id
    ),

    air_coverage AS (
        SELECT
            city_id,
            COUNT(DISTINCT date_id) AS air_quality_days
        FROM fact_air_daily
        GROUP BY city_id
    )

    SELECT
        c.city_name,
        COALESCE(w.weather_days, 0) AS weather_days,
        COALESCE(a.air_quality_days, 0) AS air_quality_days

    FROM dim_city c

    LEFT JOIN weather_coverage w
        ON c.city_id = w.city_id

    LEFT JOIN air_coverage a
        ON c.city_id = a.city_id

    ORDER BY c.city_name
""")

    fig_coverage = px.bar(
        city_coverage,
        x="city_name",
        y=["weather_days", "air_quality_days"],
        barmode="group",
        title="Weather and Air Quality Records by City",
        labels={
            "city_name": "City",
            "value": "Number of Days",
            "variable": "Dataset"
        }
    )

    fig_coverage.update_layout(
        template="plotly_white",
        xaxis_tickangle=-45
    )

    st.plotly_chart(
        fig_coverage,
        use_container_width=True
    )

    st.dataframe(
        city_coverage,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------
    # 7. DATA QUALITY STATUS
    # --------------------------------------------------

    st.subheader("Data Quality Status")

    total_duplicates = int(
        duplicate_data["duplicate_records"].sum()
    )

    total_missing = int(
        missing_data["Missing Values"].sum()
    )

    if total_duplicates == 0:

        st.success(
            "No duplicate city-date records detected."
        )

    else:

        st.warning(
            f"{total_duplicates} duplicate city-date records detected."
        )

    if total_missing == 0:

        st.success(
            "No missing values detected in the selected columns."
        )

    else:

        st.info(
            f"{total_missing:,} missing values detected "
            "across the selected columns."
        )

    st.caption(
        "Data Source: PostgreSQL Climate Intelligence Database | "
        "Coverage: 2015–2025 | 16 German Cities"
    )
