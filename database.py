import psycopg
from pgvector.psycopg import register_vector
def get_connection():
    conn = psycopg.connect(
        host="localhost",
        port=5432,
        dbname="local_llm_db",
        user="raguser",
        password="Rajisakthi@0912"
    )
    register_vector(conn)

    return conn
