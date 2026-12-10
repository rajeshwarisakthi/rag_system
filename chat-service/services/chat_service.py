
import os
import re
import json
import time
import logging

from pathlib import Path

import httpx

from services.llm_client import generate_chat_completion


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



def generate_answer(question, retrieved_chunks, provider='ollama'):

    logger.info(
        "Generating answer using LLM | Provider: %s | Retrieved chunks: %s",
        provider,
        len(retrieved_chunks)
    )

    start_time = time.perf_counter()

    context_parts = []

    for chunk in retrieved_chunks:

        context_parts.append(
            f"""
Source: {chunk.get("source")}
PDF Page Number: {chunk.get("page_number")}
Printed Page Number: {chunk.get("printed_page_number")}
Lesson Title: {chunk.get("lesson_title")}
Chapter Number: {chunk.get("chapter_number")}
Chapter Title: {chunk.get("chapter_title")}
Section Title: {chunk.get("section_title")}
Retrieval Type: {chunk.get("retrieval_type")}

Content:
{chunk.get("content")}
"""
        )

    context = "\n\n".join(context_parts)

    instructions = """
You are a document-based learning assistant.

Answer the user's question using ONLY the supplied document context.

Return valid JSON with exactly these two fields:

{
    "short_answer": "A brief answer with relevant source page citation.",
    "long_answer": "A detailed explanation with relevant source page citation."
}

Rules:

1. Use only information present in the supplied context.
2. Never invent facts, examples, names, chapter numbers,
   lesson titles, or page numbers.
3. Explain concepts clearly using simple English.
4. Include the PDF page number in the answer whenever
   the supporting page number is available.
5. Use this citation format:
   [Source: filename, PDF page: number]
6. If a printed page number is available, distinguish it
   from the PDF page number.
7. If multiple pages support the answer, cite the relevant
   pages individually.
8. For exact page questions, answer only from the supplied
   page content. Do not introduce information from other pages.
9. If the requested information is unavailable in the context,
   clearly say that it was not found in the supplied documents.
10. Do not guess missing chapter or lesson metadata.
11. The short answer should contain approximately 2-3 sentences.
12. The long answer should explain the topic with useful details.
13. Return valid JSON only.
14. Do not use Markdown code fences.
"""

    user_prompt = f"""
Document Context:

{context}

User Question:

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
        answer_text = generate_chat_completion(messages, provider)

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


def chat_with_documents(question, user_id, token, collection_id, top_k=3, provider='ollama'):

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
        retrieved_chunks,
        provider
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
