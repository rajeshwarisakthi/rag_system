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
        "http://localhost:5173",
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