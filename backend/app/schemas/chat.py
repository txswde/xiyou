from pydantic import BaseModel, Field

from backend.app.schemas.search import SearchResult


class ChatRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=10)


class ChatResponse(BaseModel):
    trace_id: str
    answer: str
    citations: list[SearchResult]
    used_llm: bool
