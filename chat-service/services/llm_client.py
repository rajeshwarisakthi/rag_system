import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434/v1"
)

OLLAMA_API_KEY = os.getenv(
    "OLLAMA_API_KEY",
    "ollama"
)

OLLAMA_CHAT_MODEL = os.getenv(
    "OLLAMA_CHAT_MODEL",
    "qwen2.5:3b"
)

OPENAI_BASE_URL = os.getenv(
    "OPENAI_BASE_URL",
    "https://api.openai.com/v1"
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

OPENAI_MODEL = os.getenv("OPENAI_MODEL")


def generate_chat_completion(messages):

    if LLM_PROVIDER == "ollama":

        base_url = OLLAMA_BASE_URL
        api_key = OLLAMA_API_KEY
        model = OLLAMA_CHAT_MODEL

    elif LLM_PROVIDER == "openai":

        if not OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY is missing from the root .env file."
            )

        if not OPENAI_MODEL:
            raise ValueError(
                "OPENAI_MODEL is missing from the root .env file."
            )

        base_url = OPENAI_BASE_URL
        api_key = OPENAI_API_KEY
        model = OPENAI_MODEL

    else:
        raise ValueError(
            "Invalid LLM_PROVIDER. Choose 'ollama' or 'openai'."
        )

    print("Using LLM provider:", LLM_PROVIDER)
    print("Using model:", model)

    client = OpenAI(
        base_url=base_url,
        api_key=api_key
    )

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,
        response_format={"type": "json_object"}
    )

    return response.choices[0].message.content
