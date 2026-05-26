from __future__ import annotations

import httpx

from backend.app.core.config import settings


class DashScopeCrossEncoderReranker:
    def __init__(self) -> None:
        self.api_key = settings.rerank_api_key or settings.qwen_api_key
        self.enabled = settings.cross_encoder_enabled and bool(self.api_key)

    def rerank(self, query: str, candidates: list[dict], limit: int) -> list[dict]:
        if not self.enabled or not candidates:
            return candidates[:limit]

        documents = [_document_text(item) for item in candidates]
        payload = {
            "model": settings.rerank_model,
            "input": {
                "query": query,
                "documents": documents,
            },
            "parameters": {
                "return_documents": False,
                "top_n": min(limit, len(candidates)),
            },
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        response = httpx.post(settings.rerank_url, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        data = response.json()
        results = data.get("output", {}).get("results", [])

        reranked = []
        for rank, result in enumerate(results, start=1):
            index = result.get("index")
            if index is None or index >= len(candidates):
                continue
            item = dict(candidates[index])
            score = float(result.get("relevance_score", 0))
            item["cross_encoder_score"] = score
            item["cross_encoder_rank"] = rank
            item["score"] = score
            reranked.append(item)

        return reranked[:limit] if reranked else candidates[:limit]


def _document_text(item: dict) -> str:
    title = item.get("title", "")
    content = item.get("content", "")
    return f"{title}\n{content[:1600]}"
