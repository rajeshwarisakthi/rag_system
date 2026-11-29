import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


# Project root directory
ROOT_DIR = Path(__file__).resolve().parents[1]

# Load environment variables
load_dotenv(ROOT_DIR / ".env")


# Database connection function
def get_connection():

    conn = psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "local_llm_db"),
        user=os.getenv("DB_USER", "raguser"),
        password=os.getenv("DB_PASSWORD"),
        connect_timeout=10
    )

    return conn
