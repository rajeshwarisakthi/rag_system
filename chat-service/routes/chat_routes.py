from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from uuid import UUID

from services.chat_service import chat_with_documents
from auth import get_current_user


router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)


class ChatRequest(BaseModel):

    question: str = Field(min_length=1)

    top_k: int = Field(
        default=3,
        ge=1,
        le=20
    )

    collection_id: UUID


@router.post("")
def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):

    try:

        print("Authenticated user ID:", current_user["user_id"])

        result = chat_with_documents(
            question=request.question.strip(),
            top_k=request.top_k,
            user_id=current_user["user_id"],
            token=current_user["token"],
            collection_id=request.collection_id
        )

        return result

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="An error occurred while generating the answer. Check the Chat Service logs."
        )