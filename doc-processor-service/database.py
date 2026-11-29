import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

load_dotenv()


def get_connection():

    conn = psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "local_llm_db"),
        user=os.getenv("DB_USER", "raguser"),
        password=os.getenv("DB_PASSWORD")
    )

    register_vector(conn)

    return conn