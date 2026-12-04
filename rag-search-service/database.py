import os
import logging

from pathlib import Path
from dotenv import load_dotenv

import psycopg
from pgvector.psycopg import register_vector


logger = logging.getLogger("rag-search")


# Load the root project .env file
ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


def get_connection():

    try:
        conn = psycopg.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "local_rag_db"),
            user=os.getenv("DB_USER", "raguser"),
            password=os.getenv("DB_PASSWORD")
        )

        register_vector(conn)

        logger.debug("PostgreSQL connection established successfully")

        return conn

    except Exception:
        logger.exception("PostgreSQL connection failed")
        raise