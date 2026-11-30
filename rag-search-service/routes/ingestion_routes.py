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
    lesson_title: str | None = None
    page_text: str


class PageBatchRequest(BaseModel):
    pages: list[PageInput] = Field(min_length=1, max_length=20)


@router.post("")
def create_job(
    request: CreateJobRequest,
    current_user_id: int = Depends(get_current_user)
):
    try:
        filename = Path(request.filename).name

        if not filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed."
            )

        return create_ingestion_job(
            filename,
            request.total_pages,
            current_user_id,
            request.collection_id
        )

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception as error:
        print("Create ingestion job error:", error)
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
    try:
        pages = [
            page.model_dump()
            for page in request.pages
        ]

        return save_page_batch(
            job_id,
            current_user_id,
            pages
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print("Save page batch error:", error)
        raise HTTPException(
            status_code=500,
            detail="Unable to save PDF pages."
        )


@router.post("/{job_id}/complete")
def complete_upload(
    job_id: UUID,
    current_user_id: int = Depends(get_current_user)
):
    try:
        return complete_page_upload(
            job_id,
            current_user_id
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print("Complete upload error:", error)
        raise HTTPException(
            status_code=500,
            detail="Unable to complete PDF upload."
        )

@router.get("")
def get_all_jobs(
    current_user_id: int = Depends(get_current_user)
):
    try:
        return get_user_ingestion_jobs(current_user_id)

    except Exception as error:
        print("Get all ingestion jobs error:", error)
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve ingestion jobs."
        )
        
        
@router.post("/{job_id}/retry")
def retry_job(
    job_id: UUID,
    current_user_id: int = Depends(get_current_user)
):
    try:
        result = retry_ingestion_job(job_id, current_user_id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Ingestion job not found."
            )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception as error:
        print("Retry ingestion job error:", error)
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

        if not result:
            raise HTTPException(
                status_code=404,
                detail="Ingestion job not found."
            )

        return result

    except HTTPException:
        raise

    except Exception as error:
        print("Get ingestion status error:", error)
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve ingestion status."
        )
