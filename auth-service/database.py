import os
import logging
from pathlib import Path

import psycopg
from dotenv import load_dotenv


logger = logging.getLogger("auth-service")


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[1]

# Load environment variables
load_dotenv(ROOT_DIR / ".env")


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    try:

        conn = psycopg.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "local_llm_db"),
            user=os.getenv("DB_USER", "raguser"),
            password=os.getenv("DB_PASSWORD"),
            connect_timeout=10
        )

        logger.info("PostgreSQL connection established successfully")

        return conn

    except psycopg.Error:

        logger.exception("PostgreSQL database connection failed")

        raise