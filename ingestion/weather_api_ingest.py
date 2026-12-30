import requests
import json
from datetime import datetime, timezone
from pathlib import Path
import os
from dotenv import load_dotenv

CITIES = {
    "Chennai": {"lat": 13.08, "lon": 80.27},
    "Bengaluru": {"lat": 12.97, "lon": 77.59},
    "Mumbai": {"lat": 19.08, "lon": 72.88},
    "Delhi": {"lat": 28.61, "lon": 77.21},
    "Jaipur": {"lat": 26.91, "lon": 75.79},
}

BASE_DIR = Path(__file__).resolve().parent
env_path = BASE_DIR/".env"
load_dotenv(env_path)

API_KEY = os.getenv("WEATHER_API_KEY")

def get_weather_data(coords):
    lat = coords["lat"]
    lon = coords["lon"]

    #https://api.weatherapi.com/v1/forecast.json?lat={lat}&lon={lon}&key={API key}
    params = {
        "q": f"{lat},{lon}",
        "days": 1,
        "key": API_KEY
    }

    url = "https://api.weatherapi.com/v1/forecast.json"

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()

    return response.json()

def main():
    provider = "WeatherAPI"

    for city, coords in CITIES.items():
        print(f"City: {city} and Coordinates: [{coords['lat']}, {coords['lon']}]")
        try:
            weather_data = get_weather_data(coords)

            now = datetime.now(timezone.utc)
            collected_at = now.isoformat()
            timestamp_filename = now.strftime("%Y-%m-%d_%H-%M-%S")

            collected_data = {
                "provider": provider,
                "city": city,
                "collected_at": collected_at,
                "response": weather_data
            }

            date_folder = now.strftime("%Y-%m-%d")

            file_path = Path("raw_data")/"weather_api"/date_folder/f"{city}_{timestamp_filename}_weather.json"
            file_path.parent.mkdir(parents=True, exist_ok=True)
                                            
            with open(file_path, "w") as file:
                json.dump(collected_data, file, indent=4)

        except requests.exceptions.RequestException as e:
            print(f"Error occurred while fetching weather data for {city}: {e}")
            continue

if __name__ == "__main__":
        main()