
import asyncio
import uuid
import logging

from logging_config import setup_logging

from services.ingestion_service import (
    claim_next_job,
    process_ingestion_job,
    record_job_failure
)


POLL_INTERVAL_SECONDS = 3

logger = setup_logging("rag-search")


async def worker_loop():
    worker_id = str(uuid.uuid4())

    logger.info("RAG ingestion worker started | Worker ID: %s", worker_id)

    while True:
        job_id = None

        try:
            job_id = await asyncio.to_thread(
                claim_next_job,
                worker_id
            )

            if job_id is None:
                await asyncio.sleep(POLL_INTERVAL_SECONDS)
                continue

            logger.info(
                "Processing ingestion job | Job ID: %s",
                job_id
            )

            await process_ingestion_job(job_id)

            logger.info(
                "Ingestion job completed | Job ID: %s",
                job_id
            )

        except Exception as error:
            logger.error(
                "Worker failed | Job ID: %s | Exception type: %s",
                job_id,
                type(error).__name__
            )

            if job_id is not None:
                try:
                    await asyncio.to_thread(
                        record_job_failure,
                        job_id,
                        error
                    )

                except Exception as db_error:
                    logger.error(
                        "Unable to record job failure | Job ID: %s | Exception type: %s",
                        job_id,
                        type(db_error).__name__
                    )

            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(worker_loop())
