import os
from pathlib import Path

from dotenv import load_dotenv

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

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.auth_routes import router as auth_router


# Create FastAPI application
app = FastAPI(
    title="Local RAG Authentication Service",
    description="User registration, login and JWT authentication",
    version="1.0.0"
)


# Allow React frontend to communicate with Auth Service
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_ORIGIN,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register authentication routes
app.include_router(auth_router)


# Health check endpoint
@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "auth-service"
    }