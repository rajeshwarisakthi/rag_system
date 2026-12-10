
import logging
import re
import time

from database import get_connection
from embeddings import generate_embedding
from pgvector import Vector


logger = logging.getLogger("rag-search")


def extract_page_number(question):
    """
    Detect explicit PDF page requests.

    Examples:
        summarize page 20
        explain page 180
        what is on page 15?
        PDF page 25
    """

    pattern = (
        r"\b(?:pdf\s+)?page\s*"
        r"(?:number\s*)?[:#-]?\s*(\d+)\b"
    )

    match = re.search(
        pattern,
        question,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    page_number = int(match.group(1))

    if page_number <= 0:
        return None

    return page_number


def search_exact_page(
    conn,
    page_number,
    user_id,
    collection_id
):
    """
    Retrieve only the requested PDF page.

    If multiple documents in the collection contain
    the requested page number, return all matches.
    """

    rows = conn.execute(
        """
        SELECT
            page_id,
            document_id,
            page_text,
            source,
            page_number,
            lesson_title,
            printed_page_number,
            chapter_number,
            chapter_title,
            section_title
        FROM document_pages
        WHERE user_id = %s
          AND collection_id = %s
          AND page_number = %s
        ORDER BY source
        """,
        (
            user_id,
            collection_id,
            page_number
        )
    ).fetchall()

    results = []

    for row in rows:
        results.append({
            "id": row[0],
            "document_id": str(row[1]),
            "content": row[2],
            "source": row[3],
            "chunk_index": None,
            "page_number": row[4],
            "lesson_title": row[5],
            "printed_page_number": row[6],
            "chapter_number": row[7],
            "chapter_title": row[8],
            "section_title": row[9],
            "distance": 0.0,
            "retrieval_type": "exact_page"
        })

    return results


def search_semantic(
    conn,
    question_embedding,
    user_id,
    collection_id,
    top_k
):
    """
    Existing vector similarity search.
    """

    rows = conn.execute(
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

    return [
        {
            "id": row[0],
            "content": row[1],
            "source": row[2],
            "chunk_index": row[3],
            "page_number": row[4],
            "lesson_title": row[5],
            "distance": float(row[6]),
            "retrieval_type": "semantic"
        }
        for row in rows
    ]


def search_documents(
    question,
    user_id,
    collection_id,
    top_k=3
):
    start_time = time.perf_counter()

    logger.info(
        "Document search started | Question length: %d | Top K: %d",
        len(question),
        top_k
    )

    try:
        with get_connection() as conn:

            # Step 1: Verify collection ownership.
            collection = conn.execute(
                """
                SELECT collection_id
                FROM knowledge_collections
                WHERE collection_id = %s
                  AND user_id = %s
                """,
                (
                    collection_id,
                    user_id
                )
            ).fetchone()

            if not collection:
                raise ValueError(
                    "Collection not found or access denied."
                )

            # Step 2: Detect exact page requests.
            requested_page = extract_page_number(question)

            if requested_page is not None:

                logger.info(
                    "Exact page retrieval requested | Page: %d",
                    requested_page
                )

                retrieved_pages = search_exact_page(
                    conn=conn,
                    page_number=requested_page,
                    user_id=user_id,
                    collection_id=collection_id
                )

                duration = time.perf_counter() - start_time

                logger.info(
                    "Exact page retrieval completed | "
                    "Page: %d | Results: %d | Duration: %.3f seconds",
                    requested_page,
                    len(retrieved_pages),
                    duration
                )

                return retrieved_pages

            # Step 3: Normal semantic retrieval.
            logger.info(
                "No exact page request detected. "
                "Using semantic vector search."
            )

            embedding_start = time.perf_counter()

            question_embedding = generate_embedding(question)

            embedding_duration = (
                time.perf_counter() - embedding_start
            )

            logger.info(
                "Question embedding generated | Duration: %.3f seconds",
                embedding_duration
            )

            retrieved_chunks = search_semantic(
                conn=conn,
                question_embedding=question_embedding,
                user_id=user_id,
                collection_id=collection_id,
                top_k=top_k
            )

        duration = time.perf_counter() - start_time

        logger.info(
            "Document search completed | Results: %d | Duration: %.3f seconds",
            len(retrieved_chunks),
            duration
        )

        return retrieved_chunks

    except ValueError:
        raise

    except Exception:
        logger.exception("Document search service failed")
        raise
