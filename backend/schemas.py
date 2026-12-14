from pydantic import BaseModel, Field, ConfigDict


class ChatRequest(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=2000)

    conversation_id: str | None = None


class Source(BaseModel):

    doc_id: str
    title: str
    page: int
    score: float
    score_type: str = "cross_encoder"


class ChatResponse(BaseModel):

    answer: str
    sources: list[Source]
    conversation_id: str | None = None