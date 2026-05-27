from fastapi import APIRouter

from backend.app.core.tracing import new_trace_id, now_ms, record_trace
from backend.app.rag.service import RagService
from backend.app.schemas.search import SearchRequest, SearchResponse

router = APIRouter(prefix="/api", tags=["rag"])


@router.post("/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    trace_id = new_trace_id()
    start = now_ms()
    service = RagService()
    results = service.search(query=request.query, limit=request.limit)
    record_trace(
        {
            "trace_id": trace_id,
            "type": "search",
            "query": request.query,
            "latency_ms": round(now_ms() - start, 2),
            "result_count": len(results),
            "query_variants": results[0].get("query_variants", []) if results else [],
            "results": [
                {
                    "id": item.get("id"),
                    "title": item.get("title"),
                    "score": item.get("score"),
                    "vector_score": item.get("vector_score"),
                    "bm25_score": item.get("bm25_score"),
                    "rrf_score": item.get("rrf_score"),
                    "rerank_score": item.get("rerank_score"),
                    "cross_encoder_score": item.get("cross_encoder_score"),
                    "cross_encoder_rank": item.get("cross_encoder_rank"),
                    "query_variant": item.get("query_variant"),
                    "section_path": item.get("metadata", {}).get("section_path"),
                    "freshness": item.get("freshness", {}).get("status"),
                }
                for item in results
            ],
        }
    )
    return SearchResponse(trace_id=trace_id, query=request.query, results=results)
