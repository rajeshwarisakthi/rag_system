
import logging
import time

from database import get_connection
from embeddings import generate_embedding
from pgvector import Vector


logger = logging.getLogger("rag-search")


def search_documents(question, user_id, collection_id, top_k=3):

    start_time = time.perf_counter()

    logger.info(
        "Document search started | Question length: %d | Top K: %d",
        len(question),
        top_k
    )

    try:
        # Step 1: Generate embedding for the user question
        embedding_start = time.perf_counter()

        question_embedding = generate_embedding(question)

        embedding_duration = time.perf_counter() - embedding_start

        logger.info(
            "Question embedding generated | Duration: %.3f seconds",
            embedding_duration
        )

        # Step 2: Connect to PostgreSQL
        with get_connection() as conn:

            # Verify collection ownership.
            collection = conn.execute(
                """
                SELECT collection_id
                FROM knowledge_collections
                WHERE collection_id = %s AND user_id = %s
                """,
                (collection_id, user_id)
            ).fetchone()

            if not collection:
                logger.warning(
                    "Document search rejected | Collection unavailable"
                )
                raise ValueError("Collection not found or access denied.")

            # Search only the selected collection belonging to this user.
            logger.info("Searching selected knowledge collection")

            results = conn.execute(
                """
                SELECT
                    id,
                    content,
                    source,
                    chunk_index,
                    page_number,
                    lesson_title,
                    embedding <=> %s AS distance
                FROM documents
                WHERE user_id = %s
                  AND collection_id = %s
                ORDER BY embedding <=> %s
                LIMIT %s
                """,
                (
                    Vector(question_embedding),
                    user_id,
                    collection_id,
                    Vector(question_embedding),
                    top_k
                )
            ).fetchall()

        # Step 3: Convert database results into dictionaries
        retrieved_chunks = []

        for row in results:
            retrieved_chunks.append({
                "id": row[0],
                "content": row[1],
                "source": row[2],
                "chunk_index": row[3],
                "page_number": row[4],
                "lesson_title": row[5],
                "distance": float(row[6])
            })

        duration = time.perf_counter() - start_time

        logger.info(
            "Document search completed | Results: %d | Duration: %.3f seconds",
            len(retrieved_chunks),
            duration
        )

        # Step 4: Return relevant chunks
        return retrieved_chunks

    except ValueError:
        raise

    except Exception:
        logger.exception("Document search service failed")
        raise
