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


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


@router.post("/upload")
def upload_document(
    file: UploadFile = File(...),
    collection_id: UUID = Form(...),
    current_user_id: int = Depends(get_current_user),
    authorization: str = Header(..., alias='Authorization')
):

    print("Uploading document: ", file.filename)
    print("Authenticated user ID: ", current_user_id)

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    try:

        file_bytes = file.file.read()

        if not file_bytes:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        print("Processing document: ", file.filename)

        result = process_document(
            file_bytes,
            file.filename,
            current_user_id,
            authorization,
            collection_id
        )

        return {
            "message": "Document uploaded; ingestion queued.",
            **result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except PdfReadError:

        raise HTTPException(
            status_code=400,
            detail="The uploaded PDF is invalid or cannot be read."
        )


# --------------------------------------------------
# GET ALL UPLOADED DOCUMENTS FOR THE LOGGED-IN USER
# --------------------------------------------------

# --------------------------------------------------
# GET UPLOADED DOCUMENTS FOR THE LOGGED-IN USER
# INCLUDING THEIR KNOWLEDGE COLLECTION
# --------------------------------------------------

@router.get("")
def get_user_documents(
    current_user_id: int = Depends(get_current_user)
):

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

        return {
            "total_documents": len(documents),
            "documents": documents
        }

    except Exception as error:

        print("Error retrieving documents:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve uploaded documents."
        )