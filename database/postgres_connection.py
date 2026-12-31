import psycopg
from dotenv import load_dotenv
from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_path = PROJECT_ROOT/"ingestion"/".env"
load_dotenv(env_path)

PASSWORD = os.getenv("DB_PASSWORD")
if not PASSWORD:
    raise ValueError("DB_PASSWORD was not loaded.")

def connect_to_postgres():

    conn = psycopg.connect(
        host="localhost",
        port= 5432,
        dbname="weathertrace",
        user="postgres",
        password=PASSWORD
    )
    return conn