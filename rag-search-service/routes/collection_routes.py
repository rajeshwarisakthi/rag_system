from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import get_current_user
from services.collection_service import (
    get_user_collections,
    create_user_collection
)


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
    try:
        return {
            "total_collections": len(
                collections := get_user_collections(current_user_id)
            ),
            "collections": collections
        }

    except Exception as error:
        print("List collections error:", error)
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve collections."
        )


@router.post("")
def create_collection(
    request: CreateCollectionRequest,
    current_user_id: int = Depends(get_current_user)
):
    try:
        collection = create_user_collection(
            request.name,
            current_user_id
        )

        return {
            "message": "Collection created successfully.",
            "collection": collection
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except Exception as error:
        print("Create collection error:", error)
        raise HTTPException(
            status_code=500,
            detail="Unable to create collection."
        )
