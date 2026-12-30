import requests 
import json
from datetime import date, datetime, timezone
from pathlib import Path

CITIES= {
    "Chennai":{'latitude':13.08, 'longitude':80.27},
    "Bengaluru":{'latitude':12.97, 'longitude':77.59},
    "Mumbai":{'latitude':19.08, 'longitude':72.88},
    "Delhi":{'latitude':28.61, 'longitude':77.21},
    "Jaipur":{'latitude':26.91, 'longitude':75.79},
}

def get_weather_data(coords):
        latitude= coords['latitude']
        longitude= coords['longitude']
        param={
            'latitude': latitude,
            'longitude': longitude,
            'hourly': 'temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m',
            'timezone': 'Asia/Kolkata',
            'forecast_days': 1
        } 

        url = 'https://api.open-meteo.com/v1/forecast'
        response= requests.get(url, params=param, timeout=10)
        response.raise_for_status()

        response_data = response.json()
        return response_data

def main():
        provider= "Open-Meteo"
        for city, coords in CITIES.items():
                print(f"City: {city} and Coordinates: [{coords['latitude']}, {coords['longitude']}]")
                try:
                        weather_data = get_weather_data(coords)

                        now= datetime.now(timezone.utc)
                        collected_at= now.isoformat()
                        timestamp_filename= now.strftime("%Y-%m-%d_%H-%M-%S")

                        collected_data ={
                                "provider": provider,
                                "city": city,
                                "collected_at": collected_at,
                                "response": weather_data
                        }

                        date_folder= now.strftime("%Y-%m-%d")

                        file_path = Path("raw_data") / "open_meteo" / date_folder/ f"{city}_{timestamp_filename}_weather.json"
                        
                        file_path.parent.mkdir(parents=True, exist_ok=True)

                        with open(file_path, "w") as file:
                                json.dump(collected_data, file, indent=4)


                except requests.exceptions.RequestException as e:
                        print(f"Error fetching weather data for {city}: {e}")
                        continue
                if weather_data.get('hourly'):
                        print(f"Weather data for {city}: exists")
                else:
                        print(f"No weather data available for {city}")

if __name__ == "__main__":
        main()