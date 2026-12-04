import logging
from uuid import UUID

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends,
    Header,
    Form
)

from database import get_connection
from pypdf.errors import PdfReadError

from services.document_service import process_document
from auth import get_current_user


logger = logging.getLogger("doc-processor")


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


# --------------------------------------------------
# DOCUMENT UPLOAD API
# --------------------------------------------------

@router.post("/upload")
def upload_document(
    file: UploadFile = File(...),
    collection_id: UUID = Form(...),
    current_user_id: int = Depends(get_current_user),
    authorization: str = Header(..., alias="Authorization")
):

    logger.info("Document upload requested: %s", file.filename)

    if not file.filename or not file.filename.lower().endswith(".pdf"):

        logger.warning("Document upload rejected: invalid file type")

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    try:

        file_bytes = file.file.read()

        if not file_bytes:

            logger.warning("Document upload rejected: empty PDF file")

            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        logger.info(
            "PDF received successfully | Filename: %s | Size: %s bytes",
            file.filename,
            len(file_bytes)
        )

        result = process_document(
            file_bytes,
            file.filename,
            current_user_id,
            authorization,
            collection_id
        )

        logger.info(
            "Document ingestion queued successfully | Document ID: %s | Job ID: %s",
            result.get("document_id"),
            result.get("job_id")
        )

        return {
            "message": "Document uploaded; ingestion queued.",
            **result
        }

    except HTTPException:
        raise

    except ValueError as error:

        logger.warning("Document processing rejected: %s", error)

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except PdfReadError:

        logger.warning("Document upload rejected: invalid or unreadable PDF")

        raise HTTPException(
            status_code=400,
            detail="The uploaded PDF is invalid or cannot be read."
        )

    except Exception:

        logger.exception("Unexpected error during document upload")

        raise HTTPException(
            status_code=500,
            detail="Unable to process the uploaded document."
        )


# --------------------------------------------------
# GET UPLOADED DOCUMENTS FOR THE LOGGED-IN USER
# INCLUDING THEIR KNOWLEDGE COLLECTION
# --------------------------------------------------

@router.get("")
def get_user_documents(
    current_user_id: int = Depends(get_current_user)
):

    logger.info("Retrieving uploaded documents for authenticated user")

    try:

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    collection_id,
                    source,
                    COUNT(*) AS total_chunks,
                    COUNT(DISTINCT page_number) AS total_pages
                FROM documents
                WHERE user_id = %s
                GROUP BY collection_id, source
                ORDER BY source
                """,
                (current_user_id,)
            ).fetchall()

        documents = []

        for row in rows:

            collection_id = row[0]
            stored_source = row[1]
            total_chunks = row[2]
            total_pages = row[3]

            stored_filename = stored_source.rsplit("/", 1)[-1]

            if (
                len(stored_filename) > 37
                and stored_filename[36] == "_"
            ):

                document_id = stored_filename[:36]
                filename = stored_filename[37:]

            else:

                document_id = None
                filename = stored_filename

            documents.append({

                "document_id": document_id,

                "filename": filename,

                "collection_id": (
                    str(collection_id)
                    if collection_id
                    else None
                ),

                "total_chunks": total_chunks,

                "total_pages": total_pages

            })

        logger.info(
            "Document retrieval completed | Total documents: %s",
            len(documents)
        )

        return {
            "total_documents": len(documents),
            "documents": documents
        }

    except Exception:

        logger.exception("Database error while retrieving user documents")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve uploaded documents."
        )