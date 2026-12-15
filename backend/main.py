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

from fastapi import Depends

from backend.auth.security import (
    Employee,
    get_current_user
)

from backend.cache.response_cache import cached_answer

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
    allow_headers=["Content-Type", "Authorization"]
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
def chat(
    request: ChatRequest,
    user: Employee = Depends(get_current_user)
):

    try:

        history = []

        if request.conversation_id:

            history = get_messages(
                request.conversation_id,
                user.owner_id
            )

        if not validate_input(request.question):

            return {
                "answer": "I cannot process this request.",
                "sources": [],
                "conversation_id": request.conversation_id
            }

        standalone_question = rewrite_question(
            request.question,
            history
        )

        result = cached_answer(
            question=standalone_question,
            department=user.department,
            owner_id=user.owner_id,
            conversation_id=request.conversation_id
        )

        conversation_id = save_conversation(
            question=request.question,
            answer=result["answer"],
            sources=result["sources"],
            owner_id=user.owner_id,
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
def conversations(
    user: Employee = Depends(get_current_user)
):

    return list_conversations(user.owner_id)


@app.get("/conversations/{conversation_id}")
def conversation_messages(
    conversation_id: str,
    user: Employee = Depends(get_current_user)
):

    return get_messages(
        conversation_id,
        user.owner_id
    )


@app.get("/me")
def current_employee(
    user: Employee = Depends(get_current_user)
):

    return {
        "user_id": user.user_id,
        "department": user.department
    }