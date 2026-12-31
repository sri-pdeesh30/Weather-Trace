import json
from pathlib import Path


def extract_open_meteo(filepaths_open_meteo):
    """
    Extracts data from Open Meteo JSON files and returns a list of dictionaries.

    Args:
        filepaths (Path): Paths to the Open Meteo JSON files."""
    extracted_data= []

    for file in filepaths_open_meteo:
        with open(file, "r") as f:
            data = json.load(f)

            provider = data.get('provider')
            city = data.get('city')
            collected_at = data.get('collected_at')
            time = data.get('response').get('hourly').get('time')
            temp = data.get('response').get('hourly').get('temperature_2m')
            rh = data.get('response').get('hourly').get('relative_humidity_2m')
            precip = data.get('response').get('hourly').get('precipitation')
            wind = data.get('response').get('hourly').get('wind_speed_10m')

            if not (len(time) == len(temp) == len(rh) == len(precip) == len(wind)):
                print(f"Warning: Data length mismatch in file {file}. Expected 24 entries for each parameter.")
                continue

            for t, tem, rel_hum, prec, w in zip(time, temp, rh, precip, wind):

                extracted_data.append({
                    'provider': provider,
                    'city': city,
                    'collected_at': collected_at,
                    'time': t,
                    'temperature': tem,
                    'humidity': rel_hum,
                    'precipitation': prec,
                    'wind_speed': w
                })

    return extracted_data


def extract_weather_api(filepaths_weather_api):
    extracted_data = []

    for file in filepaths_weather_api:

        with open(file, "r") as f:
            data = json.load(f)

        provider = data["provider"]
        city = data["city"]
        collected_at = data["collected_at"]

        forecast_days = data["response"]["forecast"]["forecastday"]

        for day in forecast_days:

            hourly_records = day["hour"]

            for hour in hourly_records:

                extracted_data.append({
                    "provider": provider,
                    "city": city,
                    "collected_at": collected_at,
                    "time": hour["time"],
                    "temperature": hour["temp_c"],
                    "humidity": hour["humidity"],
                    "precipitation": hour["precip_mm"],
                    "wind_speed": hour["wind_kph"]
                })

    return extracted_data


#filepaths_open_meteo = Path("raw_data/open_meteo").rglob("*.json")
#filepaths_weather_api = Path("raw_data/weather_api").rglob("*.json")


def extract_weather_data():

    filepaths_open_meteo = Path("raw_data/open_meteo").rglob("*.json")
    filepaths_weather_api = Path("raw_data/weather_api").rglob("*.json")

    open_meteo_data = extract_open_meteo(filepaths_open_meteo)
    weather_api_data = extract_weather_api(filepaths_weather_api)

    combined_data = []

    combined_data = open_meteo_data + weather_api_data

    return combined_data

def main():
    combined_data = extract_weather_data()

    print(combined_data)
   #saving in postgres database

if __name__ == "__main__":
    extract_weather_data()