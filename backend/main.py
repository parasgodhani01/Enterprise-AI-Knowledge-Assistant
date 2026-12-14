import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.schemas import ChatRequest, ChatResponse
from backend.rag.rag_pipeline import generate_answer

from backend.database.chat_history import (
    save_conversation,
    list_conversations,
    get_messages
)

from backend.rag.conversation_context import rewrite_question
from backend.guardrails.input_guard import validate_input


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

    if not validate_input(request.question):

        return {
            "answer": "I cannot process this request.",
            "sources": [],
            "conversation_id": request.conversation_id
        }

    try:

        history = []

        if request.conversation_id:
            history = get_messages(request.conversation_id)

        standalone_question = rewrite_question(
            request.question,
            history
        )

        result = generate_answer(
            question=standalone_question,
            department="engineering"
        )

        conversation_id = save_conversation(
            question=request.question,
            answer=result["answer"],
            sources=result["sources"],
            conversation_id=request.conversation_id
        )

        return {
            **result,
            "conversation_id": conversation_id
        }

    except HTTPException:
        raise

    except Exception as error:

        logger.error(
            "Chat request failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to process your request."
        ) from error

@app.get("/conversations")
def conversations():

    return list_conversations()


@app.get("/conversations/{conversation_id}")
def conversation_messages(conversation_id: str):

    return get_messages(conversation_id)