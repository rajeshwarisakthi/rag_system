import logging
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import get_current_user
from services.ingestion_service import (
    create_ingestion_job,
    save_page_batch,
    complete_page_upload,
    get_ingestion_job,
    get_user_ingestion_jobs,
    retry_ingestion_job
)

logger = logging.getLogger("rag-search")

router = APIRouter(
    prefix="/ingestion/jobs",
    tags=["Document Ingestion"]
)


class CreateJobRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    total_pages: int = Field(ge=1)
    collection_id: UUID


class PageInput(BaseModel):
    page_number: int = Field(ge=1)
    printed_page_number: str | None = None
    lesson_title: str | None = None
    page_text: str


class PageBatchRequest(BaseModel):
    pages: list[PageInput] = Field(min_length=1, max_length=20)


@router.post("")
def create_job(
    request: CreateJobRequest,
    current_user_id: int = Depends(get_current_user)
):
    filename = Path(request.filename).name

    logger.info(
        "Ingestion job creation requested | Filename: %s | Total pages: %d",
        filename,
        request.total_pages
    )

    try:
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed."
            )

        result = create_ingestion_job(
            filename,
            request.total_pages,
            current_user_id,
            request.collection_id
        )

        logger.info(
            "Ingestion job created | Job ID: %s",
            result.get("job_id")
        )

        return result

    except HTTPException:
        raise

    except ValueError as error:
        logger.warning("Ingestion job creation rejected")
        raise HTTPException(status_code=404, detail=str(error))

    except Exception:
        logger.exception("Failed to create ingestion job")
        raise HTTPException(
            status_code=500,
            detail="Unable to create ingestion job."
        )


@router.post("/{job_id}/pages")
def upload_page_batch(
    job_id: UUID,
    request: PageBatchRequest,
    current_user_id: int = Depends(get_current_user)
):
    pages = [
        page.model_dump()
        for page in request.pages
    ]

    logger.info(
        "Page batch upload requested | Job ID: %s | Page count: %d",
        job_id,
        len(pages)
    )

    try:
        result = save_page_batch(
            job_id,
            current_user_id,
            pages
        )

        logger.info(
            "Page batch saved | Job ID: %s | Saved pages: %s",
            job_id,
            result.get("saved_pages")
        )

        return result

    except ValueError as error:
        logger.warning(
            "Page batch upload rejected | Job ID: %s",
            job_id
        )
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        logger.exception(
            "Failed to save page batch | Job ID: %s",
            job_id
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to save page batch."
        )


@router.post("/{job_id}/complete")
def complete_job(
    job_id: UUID,
    current_user_id: int = Depends(get_current_user)
):
    logger.info(
        "Ingestion completion requested | Job ID: %s",
        job_id
    )

    try:
        result = complete_page_upload(
            job_id,
            current_user_id
        )

        logger.info(
            "Ingestion job queued | Job ID: %s",
            job_id
        )

        return result

    except ValueError as error:
        logger.warning(
            "Ingestion completion rejected | Job ID: %s",
            job_id
        )
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        logger.exception(
            "Failed to complete page upload | Job ID: %s",
            job_id
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to complete page upload."
        )


@router.get("")
def list_jobs(
    current_user_id: int = Depends(get_current_user)
):
    logger.info("Ingestion job list requested")

    try:
        result = get_user_ingestion_jobs(current_user_id)

        logger.info(
            "Ingestion job list retrieved | Total jobs: %s",
            result.get("total_jobs")
        )

        return result

    except Exception:
        logger.exception("Failed to retrieve ingestion jobs")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve ingestion jobs."
        )


@router.post("/{job_id}/retry")
def retry_job(
    job_id: UUID,
    current_user_id: int = Depends(get_current_user)
):
    logger.info(
        "Ingestion retry requested | Job ID: %s",
        job_id
    )

    try:
        result = retry_ingestion_job(
            job_id,
            current_user_id
        )

        if result is None:
            logger.warning(
                "Ingestion retry job not found | Job ID: %s",
                job_id
            )
            raise HTTPException(
                status_code=404,
                detail="Ingestion job not found."
            )

        logger.info(
            "Ingestion job retry queued | Job ID: %s",
            job_id
        )

        return result

    except HTTPException:
        raise

    except ValueError as error:
        logger.warning(
            "Ingestion retry rejected | Job ID: %s",
            job_id
        )
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        logger.exception(
            "Failed to retry ingestion job | Job ID: %s",
            job_id
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retry ingestion job."
        )


@router.get("/{job_id}")
def get_job_status(
    job_id: UUID,
    current_user_id: int = Depends(get_current_user)
):
    try:
        result = get_ingestion_job(
            job_id,
            current_user_id
        )

        if result is None:
            logger.warning(
                "Ingestion job not found | Job ID: %s",
                job_id
            )
            raise HTTPException(
                status_code=404,
                detail="Ingestion job not found."
            )

        logger.info(
            "Ingestion job status retrieved | Job ID: %s",
            job_id
        )

        return result

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Failed to retrieve ingestion job | Job ID: %s",
            job_id
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve ingestion job."
        )