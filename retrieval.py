from database import get_connection
from embeddings import generate_embedding
from pgvector import Vector


def retrieve_chunks(question, top_k=3):

    question_embedding = generate_embedding(question)

    with get_connection() as conn:

        results = conn.execute(
            """
            SELECT
                id,
                content,
                source,
                chunk_index,
                embedding <=> %s AS distance
            FROM documents
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (
                Vector(question_embedding),
                Vector(question_embedding),
                top_k
            )
        ).fetchall()

    return results
