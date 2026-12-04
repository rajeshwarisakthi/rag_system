
import os
import re
import json
import time
import logging

from pathlib import Path

import httpx

from services.llm_client import LLM_PROVIDER, generate_chat_completion


logger = logging.getLogger("chat-service")


RAG_SEARCH_URL = os.getenv(
    "RAG_SEARCH_URL",
    "http://localhost:8002"
)


def retrieve_context(question, token, collection_id, top_k=3):

    logger.info(
        "Calling RAG Search Service | Top K: %s | Collection ID: %s | Question length: %s",
        top_k,
        collection_id,
        len(question.strip())
    )

    start_time = time.perf_counter()

    try:
        response = httpx.post(
            f"{RAG_SEARCH_URL}/search",

            json={
                "question": question,
                "top_k": top_k,
                "collection_id": str(collection_id)
            },

            headers={
                "Authorization": f"Bearer {token}"
            },

            timeout=120.0
        )

        response.raise_for_status()

        search_data = response.json()

        retrieved_chunks = search_data.get(
            "results",
            []
        )

        duration = time.perf_counter() - start_time

        logger.info(
            "RAG retrieval completed | Retrieved chunks: %s | Duration: %.3fs",
            len(retrieved_chunks),
            duration
        )

        return retrieved_chunks

    except Exception as error:
        duration = time.perf_counter() - start_time

        logger.error(
            "RAG retrieval failed | Exception type: %s | Duration: %.3fs",
            type(error).__name__,
            duration
        )

        raise


def parse_answer(answer_text):

    try:
        answer_data = json.loads(answer_text)

        logger.info("LLM response parsed as JSON successfully")

    except json.JSONDecodeError:

        logger.warning(
            "LLM response was not directly valid JSON | Attempting cleanup"
        )

        cleaned_text = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            answer_text.strip(),
            flags=re.IGNORECASE
        )

        answer_data = json.loads(cleaned_text)

        logger.info("LLM response parsed successfully after cleanup")

    logger.info("Answer fields extracted successfully")

    return {
        "short_answer": answer_data.get(
            "short_answer",
            "Answer not generated."
        ),
        "long_answer": answer_data.get(
            "long_answer",
            "Answer not generated."
        )
    }


def generate_answer(question, retrieved_chunks):

    logger.info(
        "Generating answer using LLM | Provider: %s | Retrieved chunks: %s",
        LLM_PROVIDER,
        len(retrieved_chunks)
    )

    start_time = time.perf_counter()

    context_parts = []

    for chunk in retrieved_chunks:

        context_parts.append(
            f"""
Lesson Title: {chunk.get("lesson_title")}
Page Number: {chunk.get("page_number")}
Source: {chunk.get("source")}

Content:
{chunk.get("content")}
"""
        )

    context = "\n\n".join(context_parts)

    instructions = """
You are a helpful question-answering assistant.

Answer the user's question using only the information
provided in the context.

Return valid JSON with exactly these two fields:

{
    "short_answer": "A brief answer in 2-3 sentences",
    "long_answer": "A detailed explanation"
}

Rules:

1. Use only the information in the provided context.
2. Do not invent or assume information.
3. The short answer must contain 2-3 sentences.
4. The long answer must explain the concept clearly.
5. Do not include lesson title, page number, or source.
6. If the answer is unavailable in the context,
   say that the information is not available
   in the uploaded documents.
7. Return valid JSON only.
8. Do not use Markdown code fences.
"""

    user_prompt = f"""
Context:

{context}

Question:

{question}

Generate the answer in the required JSON format.
"""

    messages = [
        {
            "role": "system",
            "content": instructions
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    try:
        answer_text = generate_chat_completion(messages)

        duration = time.perf_counter() - start_time

        logger.info(
            "LLM generation completed | Duration: %.3fs",
            duration
        )

    except Exception as error:
        duration = time.perf_counter() - start_time

        logger.error(
            "LLM generation failed | Exception type: %s | Duration: %.3fs",
            type(error).__name__,
            duration
        )

        raise

    answer_data = parse_answer(answer_text)

    logger.info("Answer generation and parsing completed successfully")

    return answer_data


def get_display_source(source):

    if not source:
        return None

    filename = Path(source).name

    filename = re.sub(
        r"^[0-9a-fA-F]{8}-"
        r"[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{12}_",
        "",
        filename
    )

    return filename


def chat_with_documents(question, user_id, token, collection_id, top_k=3):

    logger.info("Starting document-based chat request")

    retrieved_chunks = retrieve_context(
        question=question,
        token=token,
        collection_id=collection_id,
        top_k=top_k
    )

    if not retrieved_chunks:

        logger.warning("No relevant document chunks retrieved")

        return {
            "lesson_title": None,
            "page_number": [],
            "source": [],
            "short_answer": (
                "No relevant information found."
            ),
            "long_answer": (
                "The uploaded documents do not contain "
                "relevant information for this question."
            ),
            "sources": []
        }

    answer_data = generate_answer(
        question,
        retrieved_chunks
    )

    lesson_titles = list(dict.fromkeys(
        chunk.get("lesson_title")
        for chunk in retrieved_chunks
        if chunk.get("lesson_title")
        and chunk.get("lesson_title") != "Not identified"
    ))

    page_numbers = sorted(set(
        chunk.get("page_number")
        for chunk in retrieved_chunks
        if chunk.get("page_number") is not None
    ))

    source_names = list(dict.fromkeys(
        get_display_source(chunk.get("source"))
        for chunk in retrieved_chunks
        if chunk.get("source")
    ))

    sources = []

    for chunk in retrieved_chunks:

        sources.append({
            "source": get_display_source(
                chunk.get("source")
            ),
            "page_number": chunk.get("page_number"),
            "lesson_title": chunk.get("lesson_title"),
            "chunk_index": chunk.get("chunk_index")
        })

    logger.info(
        "Document-based chat completed | Retrieved chunks: %s | Sources: %s",
        len(retrieved_chunks),
        len(sources)
    )

    return {
        "lesson_title": (
            lesson_titles[0]
            if len(lesson_titles) == 1
            else lesson_titles
        ),
        "page_number": page_numbers,
        "source": source_names,
        "short_answer": answer_data["short_answer"],
        "long_answer": answer_data["long_answer"],
        "sources": sources
    }
