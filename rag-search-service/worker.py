import asyncio
import uuid

from services.ingestion_service import (
    claim_next_job,
    process_ingestion_job,
    record_job_failure
)


POLL_INTERVAL_SECONDS = 3


async def worker_loop():
    worker_id = str(uuid.uuid4())

    print("RAG ingestion worker started.")
    print("Worker ID:", worker_id)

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

            print("Processing ingestion job:", job_id)

            await process_ingestion_job(job_id)

            print("Completed ingestion job:", job_id)

        except Exception as error:
            print("Worker error:", error)

            if job_id is not None:
                try:
                    await asyncio.to_thread(
                        record_job_failure,
                        job_id,
                        error
                    )
                except Exception as db_error:
                    print("Unable to record job failure:", db_error)

            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(worker_loop())
