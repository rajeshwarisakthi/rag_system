import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import get_current_user
from services.collection_service import (
    get_user_collections,
    create_user_collection
)


logger = logging.getLogger("rag-search")

router = APIRouter(
    prefix="/collections",
    tags=["Knowledge Collections"]
)


class CreateCollectionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)


@router.get("")
def list_collections(
    current_user_id: int = Depends(get_current_user)
):
    logger.info("Collection list requested")

    try:
        collections = get_user_collections(current_user_id)

        logger.info(
            "Collections retrieved | Total collections: %d",
            len(collections)
        )

        return {
            "total_collections": len(collections),
            "collections": collections
        }

    except Exception:
        logger.exception("Failed to retrieve collections")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve collections."
        )


@router.post("")
def create_collection(
    request: CreateCollectionRequest,
    current_user_id: int = Depends(get_current_user)
):
    logger.info("Collection creation requested")

    try:
        collection = create_user_collection(
            request.name,
            current_user_id
        )

        logger.info("Collection created successfully")

        return {
            "message": "Collection created successfully.",
            "collection": collection
        }

    except ValueError as error:
        logger.warning("Collection creation rejected")

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except Exception:
        logger.exception("Failed to create collection")

        raise HTTPException(
            status_code=500,
            detail="Unable to create collection."
        )