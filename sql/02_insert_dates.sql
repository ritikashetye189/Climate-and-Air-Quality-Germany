INSERT INTO dim_date (
    date_id,
    full_date,
    year,
    month,
    month_name,
    quarter,
    day_of_month,
    day_of_week,
    day_name,
    is_weekend
)
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INTEGER,
    d::DATE,
    EXTRACT(YEAR FROM d)::INTEGER,
    EXTRACT(MONTH FROM d)::INTEGER,
    TO_CHAR(d, 'Month'),
    EXTRACT(QUARTER FROM d)::INTEGER,
    EXTRACT(DAY FROM d)::INTEGER,
    EXTRACT(ISODOW FROM d)::INTEGER,
    TO_CHAR(d, 'Day'),
    EXTRACT(ISODOW FROM d) IN (6, 7)
FROM generate_series(
    DATE '2015-01-01',
    DATE '2025-12-31',
    INTERVAL '1 day'
) AS d
ON CONFLICT (date_id) DO NOTHING;