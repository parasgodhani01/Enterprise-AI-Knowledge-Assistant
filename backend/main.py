import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.schemas import ChatRequest, ChatResponse
from backend.rag.rag_pipeline import generate_answer


logger = logging.getLogger(__name__)

app = FastAPI(
    title="Enterprise AI Knowledge Assistant",
    description="Enterprise RAG Application",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


@app.get("/")
def home():

    return {
        "message": "Enterprise AI Knowledge Assistant"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "knowledge-assistant"
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:

        result = generate_answer(
            question=request.question,
            department="engineering"
        )

        return result

    except Exception as error:

        logger.error(
            "RAG request failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer. Please try again."
        ) from error