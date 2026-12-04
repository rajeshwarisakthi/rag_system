
import os
import time
import logging

from pathlib import Path
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from logging_config import setup_logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logger = setup_logging("rag-search")

ROOT_DIR = Path(__file__).resolve().parents[1]

APP_ENV = os.getenv("APP_ENV", "development").lower()

if APP_ENV not in ("development", "production"):
    raise RuntimeError("APP_ENV must be development or production")

ENV_FILE = (
    ROOT_DIR / ".env.production"
    if APP_ENV == "production"
    else ROOT_DIR / ".env"
)

if not ENV_FILE.exists():
    raise RuntimeError(f"Environment file not found: {ENV_FILE}")

load_dotenv(ENV_FILE, override=False)

FRONTEND_ORIGIN = os.getenv(
    "FRONTEND_ORIGIN",
    "http://localhost:5173"
)
origins=[FRONTEND_ORIGIN, "http://localhost:5173"]

from routes.search_routes import router as search_router
from routes.ingestion_routes import router as ingestion_router
from routes.collection_routes import router as collection_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("RAG search service started successfully")

    yield

    logger.info("RAG search service stopped")


app = FastAPI(
    title="RAG Search Service",
    description="Document retrieval, ingestion and collection service.",
    version="3.0.0",
    lifespan=lifespan
)


@app.middleware("http")
async def request_logging_middleware(request, call_next):

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        duration = time.perf_counter() - start_time

        log_message = (
            "Request completed | Method: %s | Path: %s | "
            "Status: %s | Duration: %.3fs"
        )

        log_arguments = (
            request.method,
            request.url.path,
            response.status_code,
            duration
        )

        if response.status_code >= 500:
            logger.error(log_message, *log_arguments)

        elif response.status_code >= 400:
            logger.warning(log_message, *log_arguments)

        else:
            logger.info(log_message, *log_arguments)

        return response

    except Exception:
        duration = time.perf_counter() - start_time

        logger.exception(
            "Unhandled request exception | Method: %s | Path: %s | Duration: %.3fs",
            request.method,
            request.url.path,
            duration
        )

        raise


# Allow the React frontend to communicate with RAG Search Service
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routes
app.include_router(search_router)
app.include_router(ingestion_router)
app.include_router(collection_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "rag-search-service"
    }
