import logging
import time

import ollama


logger = logging.getLogger("rag-search")


def generate_embedding(text):

    start_time = time.perf_counter()

    try:
        response = ollama.embed(
            model="nomic-embed-text",
            input=text
        )

        embedding = response["embeddings"][0]

        duration = time.perf_counter() - start_time

        logger.debug(
            "Embedding generated successfully | Input length: %d | Duration: %.3fs",
            len(text),
            duration
        )

        return embedding

    except Exception:
        logger.exception(
            "Embedding generation failed | Input length: %d",
            len(text)
        )
        raise