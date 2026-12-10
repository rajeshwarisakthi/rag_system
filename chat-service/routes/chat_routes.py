
import logging

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Literal
from uuid import UUID

from services.chat_service import chat_with_documents
from auth import get_current_user


logger = logging.getLogger("chat-service")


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
    provider: Literal['ollama', 'openai', 'gemini'] = 'ollama'


@router.post("")
def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):

    logger.info(
        "Chat request received | User ID: %s | Top K: %s | Collection ID: %s | Question length: %s",
        current_user["user_id"],
        request.top_k,
        request.collection_id,
        len(request.question.strip())
    )

    try:

        result = chat_with_documents(
            question=request.question.strip(),
            top_k=request.top_k,
            user_id=current_user["user_id"],
            token=current_user["token"],
            collection_id=request.collection_id,
            provider=request.provider
        )

        logger.info(
            "Chat request completed successfully | User ID: %s",
            current_user["user_id"]
        )

        return result

    except Exception:

        logger.exception(
            "Chat request failed | User ID: %s",
            current_user["user_id"]
        )

        raise HTTPException(
            status_code=500,
            detail="An error occurred while generating the answer. Check the Chat Service logs."
        )
