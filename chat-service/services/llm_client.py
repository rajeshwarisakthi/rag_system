import os
import logging
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


logger = logging.getLogger("chat-service")

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


# Ollama configuration
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434/v1"
)

OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY", "ollama")

OLLAMA_CHAT_MODEL = os.getenv(
    "OLLAMA_CHAT_MODEL",
    "qwen2.5:3b"
)


# OpenAI configuration
OPENAI_BASE_URL = os.getenv(
    "OPENAI_BASE_URL",
    "https://api.openai.com/v1"
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL")


# Gemini configuration
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv("GEMINI_MODEL")


def generate_chat_completion(messages, provider="ollama"):

    provider = provider.lower().strip()

    if provider == "ollama":

        base_url = OLLAMA_BASE_URL
        api_key = OLLAMA_API_KEY
        model = OLLAMA_CHAT_MODEL

    elif provider == "openai":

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

    elif provider == "gemini":

        if not GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is missing from the root .env file."
            )

        if not GEMINI_MODEL:
            raise ValueError(
                "GEMINI_MODEL is missing from the root .env file."
            )

        base_url = GEMINI_BASE_URL
        api_key = GEMINI_API_KEY
        model = GEMINI_MODEL

    else:
        raise ValueError(
            "Invalid provider. Choose ollama, openai, or gemini."
        )

    logger.info(
        "LLM completion requested | Provider: %s | Model: %s",
        provider,
        model
    )

    start_time = time.perf_counter()

    try:

        client = OpenAI(
            base_url=base_url,
            api_key=api_key
        )

        request_options = {}

        # Limit generated tokens only for local Ollama inference.
        if provider == "ollama":
            request_options["extra_body"] = {
                "options": {
                    "num_predict": int(
                        os.getenv("OLLAMA_NUM_PREDICT", "768")
                    )
                }
            }

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.2,
            response_format={"type": "json_object"},
            **request_options
        )

        duration = time.perf_counter() - start_time

        logger.info(
            "LLM completion successful | Provider: %s | Model: %s | Duration: %.3fs",
            provider,
            model,
            duration
        )

        return response.choices[0].message.content

    except Exception as error:

        duration = time.perf_counter() - start_time

        logger.error(
            "LLM completion failed | Provider: %s | Model: %s | Error type: %s | Duration: %.3fs",
            provider,
            model,
            type(error).__name__,
            duration
        )

        raise
