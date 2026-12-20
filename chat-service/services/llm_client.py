import os
import logging
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


logger = logging.getLogger("chat-service")

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


# ==========================================================
# OLLAMA CONFIGURATION - EXISTING LOCAL MODEL
# ==========================================================

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434/v1"
)

OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY", "ollama")

OLLAMA_CHAT_MODEL = os.getenv(
    "OLLAMA_CHAT_MODEL",
    "qwen2.5:3b"
)


# ==========================================================
# OPENROUTER CONFIGURATION - GPT AND GEMINI
# ==========================================================

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

OPENROUTER_GPT_MODEL = os.getenv("OPENROUTER_GPT_MODEL")

OPENROUTER_GEMINI_MODEL = os.getenv("OPENROUTER_GEMINI_MODEL")


def generate_chat_completion(messages, provider="ollama"):

    provider = provider.lower().strip()

    # ------------------------------------------------------
    # OLLAMA
    # ------------------------------------------------------

    if provider == "ollama":

        base_url = OLLAMA_BASE_URL
        api_key = OLLAMA_API_KEY
        model = OLLAMA_CHAT_MODEL

    # ------------------------------------------------------
    # GPT THROUGH OPENROUTER
    # ------------------------------------------------------

    elif provider == "openai":

        if not OPENROUTER_API_KEY:
            raise ValueError(
                "OPENROUTER_API_KEY is missing from the root .env file."
            )

        if not OPENROUTER_GPT_MODEL:
            raise ValueError(
                "OPENROUTER_GPT_MODEL is missing from the root .env file."
            )

        base_url = OPENROUTER_BASE_URL
        api_key = OPENROUTER_API_KEY
        model = OPENROUTER_GPT_MODEL

    # ------------------------------------------------------
    # GEMINI THROUGH OPENROUTER
    # ------------------------------------------------------

    elif provider == "gemini":

        if not OPENROUTER_API_KEY:
            raise ValueError(
                "OPENROUTER_API_KEY is missing from the root .env file."
            )

        if not OPENROUTER_GEMINI_MODEL:
            raise ValueError(
                "OPENROUTER_GEMINI_MODEL is missing from the root .env file."
            )

        base_url = OPENROUTER_BASE_URL
        api_key = OPENROUTER_API_KEY
        model = OPENROUTER_GEMINI_MODEL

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

        # Preserve existing Ollama-specific token configuration.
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
