from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.document_routes import router as document_router


app = FastAPI(
    title="Document Processor Service",
    description="API for uploading and processing documents for RAG.",
    version="1.0.0"
)


# Allow requests from the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(document_router)


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "document-processor-service"
    }