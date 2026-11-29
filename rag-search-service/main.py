from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.search_routes import router as search_router
from routes.ingestion_routes import router as ingestion_router
from routes.collection_routes import router as collection_router


app = FastAPI(
    title="RAG Search Service",
    description="Document retrieval, ingestion and collection service.",
    version="3.0.0"
)


# Allow the React frontend to communicate with RAG Search Service
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
    ],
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
