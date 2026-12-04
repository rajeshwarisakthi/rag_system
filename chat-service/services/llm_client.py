import os
import logging
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


logger = logging.getLogger("chat-service")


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
            logger.error("OpenAI API key configuration is missing")
            raise ValueError(
                "OPENAI_API_KEY is missing from the root .env file."
            )

        if not OPENAI_MODEL:
            logger.error("OpenAI model configuration is missing")
            raise ValueError(
                "OPENAI_MODEL is missing from the root .env file."
            )

        base_url = OPENAI_BASE_URL
        api_key = OPENAI_API_KEY
        model = OPENAI_MODEL

    else:
        logger.error("Invalid LLM provider configuration")
        raise ValueError(
            "Invalid LLM_PROVIDER. Choose 'ollama' or 'openai'."
        )

    logger.info(
        "LLM completion requested | Provider: %s | Model: %s",
        LLM_PROVIDER,
        model
    )

    start_time = time.perf_counter()

    try:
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

        duration = time.perf_counter() - start_time

        logger.info(
            "LLM completion successful | Provider: %s | Model: %s | Duration: %.3fs",
            LLM_PROVIDER,
            model,
            duration
        )

        return response.choices[0].message.content

    except Exception as error:

        duration = time.perf_counter() - start_time

        logger.error(
            "LLM completion failed | Provider: %s | Model: %s | Error type: %s | Duration: %.3fs",
            LLM_PROVIDER,
            model,
            type(error).__name__,
            duration
        )

        raise
