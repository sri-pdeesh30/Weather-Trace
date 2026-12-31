from ingestion.open_meteo_ingest import main as main_open_meteo
from ingestion.weather_api_ingest import main as main_weather_api
from database.postgres_ingest import main as main_postgres

def pipeline():
    main_open_meteo()
    main_weather_api()
    main_postgres()

if __name__ == "__main__":
    pipeline()