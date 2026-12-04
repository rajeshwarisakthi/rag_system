import os
import time
from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from logging_config import setup_logging
from routes.auth_routes import router as auth_router


# --------------------------------------------------
# LOGGING
# --------------------------------------------------

logger = setup_logging("auth-service")


# --------------------------------------------------
# ENVIRONMENT CONFIGURATION
# --------------------------------------------------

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
origins= [FRONTEND_ORIGIN, "http://localhost:5173"]

# --------------------------------------------------
# APPLICATION LIFECYCLE
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Authentication service started successfully")

    yield

    logger.info("Authentication service stopped")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="Local RAG Authentication Service",
    description="User registration, login and JWT authentication",
    version="1.0.0",
    lifespan=lifespan
)


# --------------------------------------------------
# REQUEST LOGGING MIDDLEWARE
# --------------------------------------------------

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


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# ROUTES
# --------------------------------------------------

app.include_router(auth_router)


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "auth-service"
    }
