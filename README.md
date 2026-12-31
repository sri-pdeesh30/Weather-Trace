# WeatherTrace

WeatherTrace is a small Python data-engineering project that collects one day of
hourly forecasts for five Indian cities from Open-Meteo and WeatherAPI, keeps
each provider's original JSON response, normalizes selected hourly fields, and
loads the combined records into PostgreSQL.

The project is intentionally built from ordinary Python functions, Requests,
JSON files, and PostgreSQL. It does not use a workflow framework or a
distributed processing system.

## What the pipeline does

For each run, WeatherTrace:

1. Requests hourly forecasts for Chennai, Bengaluru, Mumbai, Delhi, and Jaipur
   from Open-Meteo.
2. Requests hourly forecasts for the same cities from WeatherAPI.
3. Writes every successful provider response as a raw JSON file with collection
   metadata.
4. Reads the raw files from both providers and maps their different JSON shapes
   to a common set of hourly fields.
5. Inserts the normalized records into the PostgreSQL
   `public.hourly_weather` table.

The central data fields are forecast time, temperature, relative humidity,
precipitation, and wind speed. The source provider, city, and collection time
are kept with each record so the forecasts can be identified and compared.

## Architecture

The supplied high-resolution diagram is available at
[architecture/architecture_diagram.png](architecture/architecture_diagram.png).
The Mermaid diagram below is an editable representation of the same pipeline.

```mermaid
flowchart LR
    operator["Run from repository root<br/>python run_pipeline.py"]
    runner["run_pipeline.py<br/>pipeline()"]

    subgraph acquire["1 · Collect forecasts"]
        om_step["Open-Meteo ingestion"]
        om_api["Open-Meteo Forecast API"]
        wa_step["WeatherAPI ingestion"]
        wa_api["WeatherAPI Forecast API"]
        city_list["Five configured cities<br/>coordinates in each ingester"]
        request_issue["Request / HTTP error<br/>reported for that city;<br/>continue to next city"]

        city_list --> om_step
        city_list --> wa_step
        om_step -->|"GET · hourly variables · 1 day"| om_api
        wa_step -->|"GET · forecast.json · 1 day"| wa_api
        om_api -->|"JSON response"| om_step
        wa_api -->|"JSON response"| wa_step
        om_step -.-> request_issue
        wa_step -.-> request_issue
    end

    subgraph raw["2 · Preserve raw source responses"]
        om_envelope["Open-Meteo envelope<br/>provider · city · collected_at<br/>response: original JSON"]
        raw_om["raw_data/open_meteo/<br/>date/city_timestamp_weather.json"]
        wa_envelope["WeatherAPI envelope<br/>provider · city · collected_at<br/>response: original JSON"]
        raw_wa["raw_data/weather_api/<br/>date/city_timestamp_weather.json"]
    end

    subgraph normalize["3 · Extract common hourly records"]
        extractor["extraction/weather_extraction.py"]
        om_shape["Open-Meteo shape<br/>parallel hourly arrays"]
        wa_shape["WeatherAPI shape<br/>forecastday[].hour[]"]
        common["Common record<br/>provider · city · collected_at · time<br/>temperature · humidity<br/>precipitation · wind_speed"]
    end

    subgraph persist["4 · Load into PostgreSQL"]
        loader["database/postgres_ingest.py"]
        connection["database/postgres_connection.py<br/>loads DB_PASSWORD from ingestion/.env"]
        insert["Parameterized INSERT<br/>ON CONFLICT DO NOTHING"]
        table[("PostgreSQL<br/>weathertrace.public.hourly_weather")]
        unique["Unique snapshot key<br/>provider + city + collected_at + forecast_time"]
    end

    operator --> runner
    runner -->|"1"| om_step
    om_step --> om_envelope --> raw_om
    runner -->|"2"| wa_step
    wa_step --> wa_envelope --> raw_wa
    raw_om --> extractor
    raw_wa --> extractor
    extractor --> om_shape
    extractor --> wa_shape
    om_shape --> common
    wa_shape --> common
    runner -->|"3"| loader
    common --> loader
    loader --> insert
    loader --> connection
    connection --> insert
    insert -->|"insert or skip matching snapshot"| table
    table -.-> unique

    classDef execution fill:#102A43,stroke:#49C6E5,color:#FFFFFF,stroke-width:2px
    classDef provider fill:#16324F,stroke:#64D2A0,color:#FFFFFF,stroke-width:2px
    classDef rawdata fill:#3A2D5C,stroke:#C4A7FF,color:#FFFFFF,stroke-width:2px
    classDef transform fill:#174A45,stroke:#69E0C0,color:#FFFFFF,stroke-width:2px
    classDef storage fill:#5A3418,stroke:#FFB454,color:#FFFFFF,stroke-width:2px
    classDef failure fill:#5C2630,stroke:#FF8190,color:#FFFFFF,stroke-width:2px

    class operator,runner execution
    class om_step,om_api,wa_step,wa_api,city_list provider
    class om_envelope,raw_om,wa_envelope,raw_wa rawdata
    class extractor,om_shape,wa_shape,common transform
    class loader,connection,insert,table,unique storage
    class request_issue failure
```

The pipeline calls its stages sequentially: Open-Meteo collection, WeatherAPI
collection, then extraction and database loading. The dotted error paths show
the current per-city request handling: a caught request error is printed and
the corresponding ingester continues to the next city.

## Repository layout

```text
WeatherTrace/
├── database/
│   ├── postgres_connection.py   # PostgreSQL connection configuration
│   └── postgres_ingest.py       # Extracted-record INSERT statements
├── extraction/
│   └── weather_extraction.py    # Provider-specific parsing and common records
├── ingestion/
│   ├── open_meteo_ingest.py     # Open-Meteo requests and raw JSON files
│   ├── weather_api_ingest.py    # WeatherAPI requests and raw JSON files
│   └── .env                    # Local API/database credentials; do not commit
├── raw_data/
│   ├── open_meteo/              # Captured Open-Meteo JSON responses
│   └── weather_api/             # Captured WeatherAPI JSON responses
├── run_pipeline.py              # Sequential end-to-end entry point
└── README.md
```

`raw_data/` is created and populated by successful ingestion requests. The
directory can contain multiple collection runs.

## Providers and requested data

| Provider | Endpoint used | Location input | Hourly response shape |
|---|---|---|---|
| Open-Meteo | `https://api.open-meteo.com/v1/forecast` | Latitude and longitude | Parallel arrays under `hourly`, such as `time` and `temperature_2m` |
| WeatherAPI | `https://api.weatherapi.com/v1/forecast.json` | `q` set to `"latitude,longitude"` | Hourly objects under `forecast.forecastday[].hour[]` |

Both ingesters request a one-day hourly forecast for:

- Temperature
- Relative humidity
- Precipitation
- Wind speed

Open-Meteo is configured with the `Asia/Kolkata` timezone. WeatherAPI returns
the forecast in the requested location's local time. The five configured
cities are all in India.

The configured city coordinates are approximate city-center coordinates:

| City | Latitude | Longitude |
|---|---:|---:|
| Chennai | 13.08 | 80.27 |
| Bengaluru | 12.97 | 77.59 |
| Mumbai | 19.08 | 72.88 |
| Delhi | 28.61 | 77.21 |
| Jaipur | 26.91 | 75.79 |

## Raw JSON and collection metadata

The raw files preserve the full response returned by each provider. Each file
wraps that unmodified provider payload with a small amount of collection
metadata:

```json
{
  "provider": "WeatherAPI",
  "city": "Chennai",
  "collected_at": "2026-12-31T04:25:17.123456+00:00",
  "response": {
    "...": "original provider response fields are retained here"
  }
}
```

The output paths follow this pattern:

```text
raw_data/<provider>/<UTC collection date>/<city>_<UTC timestamp>_weather.json
```

The `collected_at` value identifies when WeatherTrace retrieved the forecast;
the provider response's hourly times identify when the forecast applies.
Keeping both concepts separate makes it possible to compare forecasts from
different collection runs and to revisit extraction decisions without
requesting the APIs again.

## Normalized hourly records

The providers return different JSON structures, so the extractor uses a
provider-specific parser for each shape and emits the same logical fields:

| Common field | Open-Meteo source | WeatherAPI source | Meaning / unit |
|---|---|---|---|
| `provider` | Raw-file metadata | Raw-file metadata | Provider name |
| `city` | Raw-file metadata | Raw-file metadata | Configured city |
| `collected_at` | Raw-file metadata | Raw-file metadata | UTC time the response was collected |
| `time` | `response.hourly.time[]` | `response.forecast.forecastday[].hour[].time` | Forecast hour in local time |
| `temperature` | `temperature_2m[]` | `temp_c` | Degrees Celsius |
| `humidity` | `relative_humidity_2m[]` | `humidity` | Percent |
| `precipitation` | `precipitation[]` | `precip_mm` | Millimeters |
| `wind_speed` | `wind_speed_10m[]` | `wind_kph` | Kilometers per hour |

Open-Meteo provides parallel arrays; the extractor combines values at the same
array index into one hourly record. WeatherAPI provides one object per hour, so
the extractor reads the matching fields from each object.

## PostgreSQL database schema

The loader expects a local database named `weathertrace` and a table named
`public.hourly_weather`. Create the database once in pgAdmin or with `psql`:

```sql
CREATE DATABASE weathertrace;
```

Connect to `weathertrace`, then run this table definition:

```sql
CREATE TABLE IF NOT EXISTS public.hourly_weather (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    provider TEXT NOT NULL,
    city TEXT NOT NULL,
    collected_at TIMESTAMPTZ NOT NULL,
    forecast_time TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    temperature_c DOUBLE PRECISION,
    humidity_percent DOUBLE PRECISION,
    precipitation_mm DOUBLE PRECISION,
    wind_speed_kph DOUBLE PRECISION,
    CONSTRAINT uq_hourly_weather_snapshot
        UNIQUE (provider, city, collected_at, forecast_time)
);
```

### Column meanings

| Column | PostgreSQL type | Purpose |
|---|---|---|
| `id` | `BIGINT` identity, primary key | Database-generated row identifier |
| `provider` | `TEXT` | `Open-Meteo` or `WeatherAPI` |
| `city` | `TEXT` | City name associated with the forecast |
| `collected_at` | `TIMESTAMPTZ` | UTC time WeatherTrace collected the provider response |
| `forecast_time` | `TIMESTAMP WITHOUT TIME ZONE` | Local forecast time; currently India local time |
| `temperature_c` | `DOUBLE PRECISION` | Forecast temperature in degrees Celsius |
| `humidity_percent` | `DOUBLE PRECISION` | Relative humidity percentage |
| `precipitation_mm` | `DOUBLE PRECISION` | Forecast precipitation in millimeters |
| `wind_speed_kph` | `DOUBLE PRECISION` | Wind speed in kilometers per hour |

The unique key identifies one provider's hourly forecast within one city and
one collection snapshot. `postgres_ingest.py` uses that key in
`ON CONFLICT ... DO NOTHING`, so reprocessing the same raw files does not
insert duplicate rows for the same snapshot. A later collection has a new
`collected_at`, so it is retained as a distinct forecast snapshot.

`TIMESTAMPTZ` is used for collection time because it represents a point in time
with timezone awareness. `forecast_time` is stored without a timezone because
the current locations are all in India and the provider hourly times are local
times. If the project expands to locations in other time zones, revisit this
choice and consider normalizing forecast times to UTC or storing an explicit
timezone identifier.

> `CREATE TABLE IF NOT EXISTS` does not modify a table that already exists with
> a different definition. If the existing table differs from this schema,
> inspect and migrate it before running the loader.

## Setup

### 1. Requirements

- Python 3 and `pip`
- A running local PostgreSQL server
- A WeatherAPI API key
- Network access to the weather providers

Open-Meteo does not require an API key for the endpoint used here. WeatherAPI
requires a key for forecast requests.

### 2. Install Python packages

There is currently no dependency manifest in the repository. From the
repository root, create a virtual environment and install the packages used by
the scripts:

```powershell
cd D:\WeatherTrace
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install requests python-dotenv "psycopg[binary]"
```

The final command installs Requests for HTTP calls, `python-dotenv` for loading
local configuration, and Psycopg 3 with its binary distribution for the
PostgreSQL connection.

### 3. Configure local credentials

Create `ingestion\.env` with these entries:

```dotenv
WEATHER_API_KEY=replace_with_your_weatherapi_key
DB_PASSWORD=replace_with_the_password_for_the_local_postgres_user
```

The WeatherAPI key is read by `ingestion/weather_api_ingest.py`. The database
password is read by `database/postgres_connection.py`. The current database
connection settings are otherwise configured in that Python module:

- Host: `localhost`
- Port: `5432`
- Database: `weathertrace`
- User: `postgres`

The root `.gitignore` ignores `.env` files. Keep real credentials in the local
ignored file; do not paste them into source code, commit them, or share them in
logs or screenshots. If a credential was ever committed, rotate it: adding it
to `.gitignore` does not erase it from prior Git history.

### 4. Create the PostgreSQL database and table

In pgAdmin:

1. Connect to the local PostgreSQL server.
2. Create a database named `weathertrace`.
3. Open Query Tool for `weathertrace`.
4. Run the `CREATE TABLE` statement in the schema section above.

The configured user must be allowed to connect to the database and insert rows
into `public.hourly_weather`.

### 5. Run the complete pipeline

Run from the repository root. The current ingestion and extraction paths are
relative to the working directory:

```powershell
cd D:\WeatherTrace
.\.venv\Scripts\python.exe run_pipeline.py
```

The pipeline runs these functions in order:

1. `ingestion.open_meteo_ingest.main()`
2. `ingestion.weather_api_ingest.main()`
3. `database.postgres_ingest.main()`

The last stage reads the raw JSON files, normalizes them, and inserts the
records. A normal successful collection makes ten provider requests: five
cities for each of the two providers. Each provider/city response is saved as
its own raw JSON file.

## Verify the results

Run these queries in pgAdmin's Query Tool connected to `weathertrace`.

Count stored hourly rows:

```sql
SELECT COUNT(*) AS row_count
FROM public.hourly_weather;
```

Inspect coverage for each provider and city:

```sql
SELECT provider, city, COUNT(*) AS hourly_rows
FROM public.hourly_weather
GROUP BY provider, city
ORDER BY provider, city;
```

See collection snapshots and their row counts:

```sql
SELECT provider, city, collected_at, COUNT(*) AS hourly_rows
FROM public.hourly_weather
GROUP BY provider, city, collected_at
ORDER BY collected_at DESC, provider, city;
```

Inspect a few recent records:

```sql
SELECT
    provider,
    city,
    collected_at,
    forecast_time,
    temperature_c,
    humidity_percent,
    precipitation_mm,
    wind_speed_kph
FROM public.hourly_weather
ORDER BY collected_at DESC, provider, city, forecast_time
LIMIT 20;
```

The loader's message, `Processed N extracted records.`, reports the number of
records passed to the insert loop. Because `ON CONFLICT DO NOTHING` can skip
rows already in the table, that message is not necessarily the number of rows
newly inserted. Use the SQL queries above to inspect the actual database state.

## Failure handling and current behavior

- Each ingester catches `requests.exceptions.RequestException` around a city
  request, reports the error, and continues to the next city.
- An API failure for one city does not intentionally stop requests for the
  remaining cities.
- PostgreSQL connection and insert errors are not silently ignored; they
  propagate and stop the pipeline.
- The database stage scans all matching raw JSON files under both provider
  directories, including files from earlier runs. A provider request failure
  does not prevent the loader from processing older files that are still
  present.
- Each run creates new collection timestamps. Therefore, a later run is a new
  forecast snapshot even if some forecast values happen to be unchanged.
- The raw-data paths are relative. Running from a different working directory
  can cause files to be written or searched for in the wrong location. Run
  `run_pipeline.py` from `D:\WeatherTrace` until paths are anchored to the
  project directory.
- Raw filenames have second-level timestamp precision. Avoid starting multiple
  runs for the same provider and city within the same second, or a filename
  could be overwritten.

## Troubleshooting

### `password authentication failed for user "postgres"`

Check that `DB_PASSWORD` in `ingestion\.env` matches the password for the
PostgreSQL server configured in `database/postgres_connection.py`. A pgAdmin
saved password may not match the value in `.env`. Do not share the password
when asking for help.

### `relation "hourly_weather" does not exist`

The table has not been created in the `weathertrace` database, or the Query
Tool was connected to a different database. Run the schema SQL above while
connected to `weathertrace`.

### `there is no unique or exclusion constraint matching the ON CONFLICT specification`

The table does not have the unique constraint on
`(provider, city, collected_at, forecast_time)` expected by the loader. Check
the table definition and add the matching constraint before retrying.

### API errors or missing raw files

Verify the `WEATHER_API_KEY` value, network access, and that the pipeline is
running from the repository root. Open-Meteo requests do not use that key.
The ingesters print request errors per city and continue, so review the console
output as well as the raw-data directories.

## Scope and next improvements

This project currently demonstrates API requests, raw-response preservation,
provider-specific JSON parsing, common-field extraction, and PostgreSQL
persistence. It does not currently include scheduled runs, retries, a
workflow orchestrator, automated schema migrations, structured logging,
automated tests, or path handling independent of the current working
directory.

Potential follow-up improvements include adding a dependency manifest,
anchoring all filesystem paths to the project root, reporting a final
success/failure summary per provider and city, and adding tests for parsing
provider sample responses.

## Provider documentation

- [Open-Meteo Forecast API](https://open-meteo.com/en/docs)
- [WeatherAPI Forecast API](https://www.weatherapi.com/docs/forecast-api/)
- [Psycopg 3 documentation](https://www.psycopg.org/psycopg3/docs/)