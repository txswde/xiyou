from typing import Any

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)


class SearchResult(BaseModel):
    id: str
    score: float
    vector_score: float | None = None
    bm25_score: float | None = None
    rrf_score: float | None = None
    cross_encoder_score: float | None = None
    cross_encoder_rank: int | None = None
    rerank_score: float | None = None
    rerank_signals: dict[str, Any] = Field(default_factory=dict)
    title: str
    source_url: str
    source_site: str
    doc_type: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    freshness: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    trace_id: str
    query: str
    results: list[SearchResult]
