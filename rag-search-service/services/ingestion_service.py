
import asyncio
import logging
import uuid
from uuid import UUID

from database import get_connection
from embeddings import generate_embedding
from pgvector import Vector


logger = logging.getLogger("rag-search")


CHUNK_SIZE = 2000
CHUNK_OVERLAP = 400

# Keep Ollama concurrency controlled.
MAX_CONCURRENT_EMBEDDINGS = 3
EMBEDDING_SEMAPHORE = asyncio.Semaphore(
    MAX_CONCURRENT_EMBEDDINGS
)


def split_into_chunks(text):
    words = text.split()
    chunks = []

    step = CHUNK_SIZE - CHUNK_OVERLAP

    for start in range(0, len(words), step):
        end = start + CHUNK_SIZE
        chunk = " ".join(words[start:end])

        if chunk:
            chunks.append(chunk)

        if end >= len(words):
            break

    return chunks


def create_ingestion_job(filename, total_pages, user_id, collection_id):
    document_id = uuid.uuid4()
    job_id = uuid.uuid4()

    source = f"{document_id}_{filename}"

    logger.info(
        "Creating ingestion job | Filename: %s | Pages: %d",
        filename,
        total_pages
    )

    with get_connection() as conn:
        collection = conn.execute(
            """
            SELECT collection_id
            FROM knowledge_collections
            WHERE collection_id = %s AND user_id = %s
            """,
            (collection_id, user_id)
        ).fetchone()

        if not collection:
            logger.warning("Ingestion job creation rejected | Collection unavailable")
            raise ValueError("Collection not found or access denied.")

        conn.execute(
            """
            INSERT INTO ingestion_jobs
            (
                job_id,
                document_id,
                filename,
                source,
                user_id,
                total_pages,
                collection_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                job_id,
                document_id,
                filename,
                source,
                user_id,
                total_pages,
                collection_id
            )
        )

    logger.info("Ingestion job created | Job ID: %s", job_id)

    return {
        "job_id": str(job_id),
        "document_id": str(document_id),
        "filename": filename,
        "total_pages": total_pages,
        "status": "receiving"
    }


def save_page_batch(job_id, user_id, pages):
    logger.info(
        "Saving ingestion page batch | Job ID: %s | Pages: %d",
        job_id,
        len(pages)
    )

    with get_connection() as conn:
        job = conn.execute(
            """
            SELECT status, total_pages
            FROM ingestion_jobs
            WHERE job_id = %s AND user_id = %s
            FOR UPDATE
            """,
            (job_id, user_id)
        ).fetchone()

        if not job:
            logger.warning("Page batch rejected | Job not found")
            raise ValueError("Ingestion job not found.")

        if job[0] != "receiving":
            logger.warning("Page batch rejected | Job is not accepting pages")
            raise ValueError("This job is no longer accepting pages.")

        total_pages = job[1]

        for page in pages:
            if page["page_number"] > total_pages:
                logger.warning(
                    "Page batch rejected | Job ID: %s | Invalid page number",
                    job_id
                )
                raise ValueError("Page number exceeds total pages.")

            conn.execute(
                """
                INSERT INTO ingestion_job_pages
                (
                    job_id,
                    page_number,
                    printed_page_number,
                    lesson_title,
                    page_text
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (job_id, page_number)
                DO UPDATE SET
                    printed_page_number = EXCLUDED.printed_page_number,
                    lesson_title = EXCLUDED.lesson_title,
                    page_text = EXCLUDED.page_text
                """,
                (
                    job_id,
                    page["page_number"],
                    page.get("printed_page_number"),
                    page.get("lesson_title"),
                    page["page_text"]
                )
            )

    logger.info(
        "Page batch saved | Job ID: %s | Saved pages: %d",
        job_id,
        len(pages)
    )

    return {"saved_pages": len(pages)}


def complete_page_upload(job_id, user_id):
    logger.info("Completing page upload | Job ID: %s", job_id)

    with get_connection() as conn:
        job = conn.execute(
            """
            SELECT total_pages, status
            FROM ingestion_jobs
            WHERE job_id = %s AND user_id = %s
            FOR UPDATE
            """,
            (job_id, user_id)
        ).fetchone()

        if not job:
            raise ValueError("Ingestion job not found.")

        total_pages, status = job

        if status != "receiving":
            raise ValueError("This job cannot be completed.")

        saved_pages = conn.execute(
            """
            SELECT COUNT(*)
            FROM ingestion_job_pages
            WHERE job_id = %s
            """,
            (job_id,)
        ).fetchone()[0]

        if saved_pages != total_pages:
            logger.warning(
                "Page upload incomplete | Job ID: %s | Expected: %d | Received: %d",
                job_id,
                total_pages,
                saved_pages
            )

            raise ValueError(
                f"Expected {total_pages} pages, but received {saved_pages}."
            )

        conn.execute(
            """
            UPDATE ingestion_jobs
            SET status = 'queued',
                updated_at = NOW()
            WHERE job_id = %s
            """,
            (job_id,)
        )

    logger.info("Ingestion job queued | Job ID: %s", job_id)

    return {
        "job_id": str(job_id),
        "status": "queued",
        "total_pages": total_pages
    }


def get_ingestion_job(job_id, user_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                job_id,
                document_id,
                filename,
                status,
                total_pages,
                last_completed_page,
                total_chunks,
                error_message
            FROM ingestion_jobs
            WHERE job_id = %s AND user_id = %s
            """,
            (job_id, user_id)
        ).fetchone()

    if not row:
        logger.warning("Ingestion job lookup returned no result")
        return None

    logger.info("Ingestion job retrieved | Job ID: %s", job_id)

    return {
        "job_id": str(row[0]),
        "document_id": str(row[1]),
        "filename": row[2],
        "status": row[3],
        "total_pages": row[4],
        "last_completed_page": row[5],
        "total_chunks": row[6],
        "error_message": row[7]
    }


def get_user_ingestion_jobs(user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                job_id,
                document_id,
                filename,
                status,
                total_pages,
                last_completed_page,
                total_chunks,
                error_message,
                collection_id
            FROM ingestion_jobs
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (user_id,)
        ).fetchall()

    jobs = []

    for row in rows:
        jobs.append({
            "job_id": str(row[0]),
            "document_id": str(row[1]),
            "filename": row[2],
            "status": row[3],
            "total_pages": row[4],
            "last_completed_page": row[5],
            "total_chunks": row[6],
            "error_message": row[7],
            "collection_id": str(row[8]) if row[8] else None
        })

    logger.info(
        "User ingestion jobs retrieved | Total jobs: %d",
        len(jobs)
    )

    return {
        "total_jobs": len(jobs),
        "jobs": jobs
    }


async def generate_embedding_limited(chunk):
    async with EMBEDDING_SEMAPHORE:
        return await asyncio.to_thread(
            generate_embedding,
            chunk
        )


def claim_next_job(worker_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            WITH candidate AS (
                SELECT job_id
                FROM ingestion_jobs
                WHERE status = 'queued'
                   OR (
                       status = 'processing'
                       AND locked_at < NOW() - INTERVAL '5 minutes'
                   )
                ORDER BY created_at
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            UPDATE ingestion_jobs AS jobs
            SET status = 'processing',
                worker_id = %s,
                locked_at = NOW(),
                attempt_count = attempt_count + 1,
                updated_at = NOW()
            FROM candidate
            WHERE jobs.job_id = candidate.job_id
            RETURNING jobs.job_id
            """,
            (worker_id,)
        ).fetchone()

    if row:
        logger.info("Worker claimed ingestion job | Job ID: %s", row[0])

    return row[0] if row else None


def get_next_page(job_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                jobs.last_completed_page,
                jobs.total_pages,
                pages.page_number,
                pages.lesson_title,
                pages.page_text,
                jobs.source,
                jobs.user_id,
                jobs.next_chunk_index
            FROM ingestion_jobs AS jobs
            LEFT JOIN ingestion_job_pages AS pages
                ON pages.job_id = jobs.job_id
                AND pages.page_number = jobs.last_completed_page + 1
            WHERE jobs.job_id = %s
            """,
            (job_id,)
        ).fetchone()

    return row


def save_processed_page(
    job_id,
    page_number,
    next_chunk_index,
    chunks,
    embeddings
):
    with get_connection() as conn:
        job = conn.execute(
            """
            SELECT
                document_id,
                source,
                user_id,
                last_completed_page,
                collection_id
            FROM ingestion_jobs
            WHERE job_id = %s
            FOR UPDATE
            """,
            (job_id,)
        ).fetchone()

        if not job:
            raise ValueError("Ingestion job no longer exists.")

        (
            document_id,
            source,
            user_id,
            last_completed_page,
            collection_id
        ) = job

        if last_completed_page >= page_number:
            return

        if last_completed_page != page_number - 1:
            raise ValueError("Invalid ingestion checkpoint sequence.")

        # Retrieve the original complete page text.
        page = conn.execute(
            """
            SELECT printed_page_number, lesson_title, page_text
            FROM ingestion_job_pages
            WHERE job_id = %s
              AND page_number = %s
            """,
            (job_id, page_number)
        ).fetchone()

        if not page:
            raise ValueError(
                f"Original text for page {page_number} was not found."
            )

        printed_page_number, lesson_title, page_text = page

        # Save the complete original page permanently.
        conn.execute(
            """
            INSERT INTO document_pages
            (
                document_id,
                source,
                user_id,
                collection_id,
                page_number,
                printed_page_number,
                lesson_title,
                page_text
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (document_id, page_number)
            DO UPDATE SET
                source = EXCLUDED.source,
                user_id = EXCLUDED.user_id,
                collection_id = EXCLUDED.collection_id,
                printed_page_number = EXCLUDED.printed_page_number,
                lesson_title = EXCLUDED.lesson_title,
                page_text = EXCLUDED.page_text,
                updated_at = NOW()
            """,
            (
                document_id,
                source,
                user_id,
                collection_id,
                page_number,
                printed_page_number,
                lesson_title,
                page_text
            )
        )

        # Preserve the existing chunk and embedding storage.
        if len(chunks) != len(embeddings):
            raise ValueError(
                "Chunk count and embedding count do not match."
            )

        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings)
        ):
            conn.execute(
                """
                INSERT INTO documents
                (
                    content,
                    embedding,
                    source,
                    chunk_index,
                    page_number,
                    lesson_title,
                    user_id,
                    collection_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (source, chunk_index) DO NOTHING
                """,
                (
                    chunk,
                    Vector(embedding),
                    source,
                    next_chunk_index + index,
                    page_number,
                    lesson_title,
                    user_id,
                    collection_id
                )
            )

        # Update the ingestion checkpoint.
        conn.execute(
            """
            UPDATE ingestion_jobs
            SET last_completed_page = %s,
                next_chunk_index = %s,
                total_chunks = total_chunks + %s,
                locked_at = NOW(),
                updated_at = NOW()
            WHERE job_id = %s
            """,
            (
                page_number,
                next_chunk_index + len(chunks),
                len(chunks),
                job_id
            )
        )

    logger.info(
        "Processed page saved | Job ID: %s | Page: %d | Chunks: %d",
        job_id,
        page_number,
        len(chunks)
    )

def finish_ingestion_job(job_id):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE ingestion_jobs
            SET status = 'completed',
                worker_id = NULL,
                locked_at = NULL,
                completed_at = NOW(),
                updated_at = NOW(),
                error_message = NULL
            WHERE job_id = %s
              AND last_completed_page = total_pages
            """,
            (job_id,)
        )

    logger.info("Ingestion job completed | Job ID: %s", job_id)


def record_job_failure(job_id, error):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE ingestion_jobs
            SET status = CASE
                    WHEN attempt_count >= 5 THEN 'failed'
                    ELSE 'queued'
                END,
                worker_id = NULL,
                locked_at = NULL,
                error_message = %s,
                updated_at = NOW()
            WHERE job_id = %s
            """,
            (str(error)[:2000], job_id)
        )

    logger.error(
        "Ingestion job failure recorded | Job ID: %s | Exception type: %s",
        job_id,
        type(error).__name__
    )


async def process_ingestion_job(job_id):
    logger.info("Ingestion processing started | Job ID: %s", job_id)

    try:
        while True:
            row = await asyncio.to_thread(
                get_next_page,
                job_id
            )

            if not row:
                raise ValueError("Ingestion job not found.")

            (
                last_completed_page,
                total_pages,
                page_number,
                lesson_title,
                page_text,
                source,
                user_id,
                next_chunk_index
            ) = row

            if last_completed_page >= total_pages:
                await asyncio.to_thread(
                    finish_ingestion_job,
                    job_id
                )
                return

            if page_number is None:
                raise ValueError(
                    f"Page {last_completed_page + 1} is missing."
                )

            chunks = split_into_chunks(page_text)

            logger.info(
                "Page chunking completed | Job ID: %s | Page: %d | Chunks: %d",
                job_id,
                page_number,
                len(chunks)
            )

            embeddings = await asyncio.gather(
                *[
                    generate_embedding_limited(chunk)
                    for chunk in chunks
                ]
            )

            logger.info(
                "Page embeddings generated | Job ID: %s | Page: %d | Embeddings: %d",
                job_id,
                page_number,
                len(embeddings)
            )

            await asyncio.to_thread(
                save_processed_page,
                job_id,
                page_number,
                next_chunk_index,
                chunks,
                embeddings
            )

            logger.info(
                "Ingestion page processed | Job ID: %s | Page: %d/%d",
                job_id,
                page_number,
                total_pages
            )

            if page_number == total_pages:
                await asyncio.to_thread(
                    finish_ingestion_job,
                    job_id
                )
                return

    except Exception as error:
        logger.error(
            "Ingestion processing failed | Job ID: %s | Exception type: %s",
            job_id,
            type(error).__name__
        )
        raise


def retry_ingestion_job(job_id, user_id):
    logger.info("Ingestion retry requested | Job ID: %s", job_id)

    with get_connection() as conn:
        job = conn.execute(
            """
            SELECT status
            FROM ingestion_jobs
            WHERE job_id = %s AND user_id = %s
            FOR UPDATE
            """,
            (job_id, user_id)
        ).fetchone()

        if not job:
            logger.warning("Ingestion retry rejected | Job not found")
            return None

        if job[0] != "failed":
            logger.warning("Ingestion retry rejected | Job is not failed")
            raise ValueError("Only failed ingestion jobs can be retried.")

        conn.execute(
            """
            UPDATE ingestion_jobs
            SET status = 'queued',
                attempt_count = 0,
                worker_id = NULL,
                locked_at = NULL,
                error_message = NULL,
                updated_at = NOW()
            WHERE job_id = %s AND user_id = %s
            """,
            (job_id, user_id)
        )

    logger.info("Ingestion job queued for retry | Job ID: %s", job_id)

    return {
        "job_id": str(job_id),
        "status": "queued",
        "message": "Ingestion job queued for retry."
    }
