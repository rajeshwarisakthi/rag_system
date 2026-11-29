
import os
import re
import json
from pathlib import Path

import httpx

from services.llm_client import LLM_PROVIDER, generate_chat_completion


RAG_SEARCH_URL = os.getenv(
    "RAG_SEARCH_URL",
    "http://localhost:8002"
)



def retrieve_context(question, token, collection_id, top_k=3):

    print(
        "Calling RAG Search Service for user question:",
        question.strip()
    )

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

    return retrieved_chunks



def parse_answer(answer_text):

    try:
        print(answer_text)
        print("Parsing answer text as JSON")
        answer_data = json.loads(answer_text)
        print("Parsed answer data:", answer_data)
        
    except json.JSONDecodeError:

        cleaned_text = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            answer_text.strip(),
            flags=re.IGNORECASE
        )

        answer_data = json.loads(cleaned_text)
    print("short_answer: ", answer_data.get(
                "short_answer",
                "Answer not generated."
            ))
    print("long_answer: ", answer_data.get(
                "long_answer",
                "Answer not generated."
            ))
    
    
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
    print("Generate answer using LLM provider: " ,LLM_PROVIDER)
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

    print("System prompt for LLM: ", instructions)
    print("User prompt for LLM: ", user_prompt)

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

    answer_text = generate_chat_completion(messages)

    answer_data = parse_answer(answer_text)
    print("Generated answer data: ", answer_data)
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

    retrieved_chunks = retrieve_context(
        question=question,
        token=token,
        collection_id=collection_id,
        top_k=top_k
    )

    if not retrieved_chunks:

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
