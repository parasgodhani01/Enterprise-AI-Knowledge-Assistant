from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Enterprise AI Knowledge Assistant",
    description="Enterprise RAG Application",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"]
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