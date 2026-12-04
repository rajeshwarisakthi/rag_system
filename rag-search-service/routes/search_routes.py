import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from services.search_service import search_documents
from auth import get_current_user


logger = logging.getLogger("rag-search")

router = APIRouter(
    prefix="/search",
    tags=["RAG Search"]
)


class SearchRequest(BaseModel):
    question: str
    top_k: int = Field(default=3, ge=1, le=20)
    collection_id: UUID


@router.post("")
def search(
    request: SearchRequest,
    current_user_id: int = Depends(get_current_user)
):
    logger.info(
        "Document search requested | Question length: %d | Top K: %d",
        len(request.question),
        request.top_k
    )

    try:
        results = search_documents(
            request.question,
            user_id=current_user_id,
            collection_id=request.collection_id,
            top_k=request.top_k
        )

        logger.info(
            "Document search completed | Results: %d",
            len(results)
        )

        return {
            "question": request.question,
            "total_results": len(results),
            "results": results
        }

    except ValueError as error:
        logger.warning("Document search rejected")
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception:
        logger.exception("Document search failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to search documents."
        )