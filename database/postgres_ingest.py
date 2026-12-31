from datetime import datetime

from database.postgres_connection import connect_to_postgres
from extraction.weather_extraction import extract_weather_data


INSERT_SQL = """
    INSERT INTO hourly_weather (
        provider,
        city,
        collected_at,
        forecast_time,
        temperature_c,
        humidity_percent,
        precipitation_mm,
        wind_speed_kph
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (provider, city, collected_at, forecast_time) DO NOTHING
"""


def insert_weather_records(records):
    with connect_to_postgres() as conn:
        with conn.cursor() as cursor:
            for record in records:
                cursor.execute(
                    INSERT_SQL,
                    (
                        record["provider"],
                        record["city"],
                        datetime.fromisoformat(record["collected_at"]),
                        datetime.fromisoformat(record["time"]),
                        record["temperature"],
                        record["humidity"],
                        record["precipitation"],
                        record["wind_speed"],
                    ),
                )


def main():
    records = extract_weather_data()
    insert_weather_records(records)
    print(f"Processed {len(records)} extracted records.")


if __name__ == "__main__":
    main()