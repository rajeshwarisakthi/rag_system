from openai import OpenAI
from dotenv import load_dotenv

import os
import ollama


load_dotenv()


LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()


OLLAMA_CHAT_MODEL = os.getenv(
    "OLLAMA_CHAT_MODEL",
    "qwen2.5:3b"
)

OPENAI_MODEL = os.getenv(
    "OPENAI_MODEL",
    "gpt-6-luna"
)

def generate_answer(question, retrieved_chunks):

    context = "\n\n".join(
        row[1] for row in retrieved_chunks
    )
    instructions = f"""
    You are a helpful question-answering assistant.

    Answer the question using only the information
    provided in the context.

    If the answer is not available in the context,
    say that you do not have enough information.
    """
    input_text=f"""
    Context:
    {context}

    Question:
    {question}

    Answer:
    """
    if LLM_PROVIDER == "ollama":

        print(f"Using Ollama model: {OLLAMA_CHAT_MODEL}")

        response = ollama.chat(
            model=OLLAMA_CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": instructions
                },
                {
                    "role": "user",
                    "content": input_text
                }
            ]
        )

        answer = response["message"]["content"]

    elif LLM_PROVIDER == "openai":

        print(f"Using OpenAI model: {OPENAI_MODEL}")

        client = OpenAI()

        response = client.responses.create(
            model=OPENAI_MODEL,
            instructions=instructions,
            input=input_text
        )

        answer = response.output_text

    else:
        raise ValueError(
            f"Unsupported LLM provider: {LLM_PROVIDER}. "
            "Choose 'ollama' or 'openai'."
        )

    
    return answer