from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from backend.app.core.config import settings
from backend.app.freshness.checker import annotate_results
from backend.app.llm.deepseek import DeepSeekClient
from backend.app.rag.bm25 import BM25Retriever
from backend.app.rag.cross_encoder import DashScopeCrossEncoderReranker
from backend.app.rag.fusion import rrf_fusion
from backend.app.rag.prompt import build_rag_messages
from backend.app.rag.query_rewriter import rewrite_query
from backend.app.rag.reranker import LightweightReranker
from backend.app.rag.vector_store import ChunkVectorStore


class RagService:
    def __init__(self) -> None:
        self.store = get_vector_store()
        self.reranker = LightweightReranker()
        self.cross_encoder = DashScopeCrossEncoderReranker()
        self.bm25 = get_bm25_retriever()

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        candidate_limit = max(limit * 3, 10)
        query_variants = rewrite_query(query)
        recall_lists = []
        for variant in query_variants:
            try:
                vector_results = self.store.search(query=variant, limit=candidate_limit)
            except Exception:
                vector_results = []
            for item in vector_results:
                item["vector_score"] = item.get("score", 0)
                item["query_variant"] = variant
            recall_lists.append(vector_results)

            bm25_results = self.bm25.search(query=variant, limit=candidate_limit)
            for item in bm25_results:
                item["query_variant"] = variant
            recall_lists.append(bm25_results)

            keyword_results = _keyword_search(query=variant, limit=candidate_limit)
            for item in keyword_results:
                item["query_variant"] = variant
            recall_lists.append(keyword_results)

        fused = rrf_fusion(recall_lists, limit=candidate_limit)
        for item in fused:
            item["query_variants"] = query_variants
        lightweight = self.reranker.rerank(query=query, candidates=fused, limit=candidate_limit)
        try:
            results = self.cross_encoder.rerank(query=query, candidates=lightweight, limit=limit)
        except Exception:
            results = lightweight[:limit]
        return annotate_results(results)

    def answer(self, query: str, limit: int = 5) -> tuple[str, list[dict[str, Any]], bool]:
        contexts = self.search(query=query, limit=limit)
        if not contexts:
            return "当前知识库没有找到可靠依据，请补充相关官方资料后再查询。", [], False

        if not settings.deepseek_api_key:
            return _append_freshness_notice(_fallback_answer(query, contexts), contexts), contexts, False

        client = DeepSeekClient()
        messages = build_rag_messages(query, contexts)
        answer = client.chat(messages)
        return _append_freshness_notice(answer, contexts), contexts, True


def _fallback_answer(query: str, contexts: list[dict[str, Any]]) -> str:
    best = contexts[0]
    source_lines = "\n".join(f"- {item['title']}：{item['source_url']}" for item in contexts[:3])
    return (
        f"已根据知识库检索到与“{query}”最相关的资料。当前未配置 DeepSeek API Key，"
        "先返回检索式 MVP 答案：\n\n"
        f"{best['content'][:700]}\n\n"
        f"引用来源：\n{source_lines}"
    )


def _append_freshness_notice(answer: str, contexts: list[dict[str, Any]]) -> str:
    stale = [item for item in contexts if item.get("freshness", {}).get("status") == "stale"]
    unknown = [item for item in contexts if item.get("freshness", {}).get("status") == "unknown"]
    if not stale and not unknown:
        return answer

    notices = []
    if stale:
        titles = "、".join(list(dict.fromkeys(item.get("title", "") for item in stale if item.get("title")))[:3])
        notices.append(f"部分来源可能已超过新鲜度 TTL，建议更新后再用于正式办理：{titles}")
    if unknown:
        titles = "、".join(list(dict.fromkeys(item.get("title", "") for item in unknown if item.get("title")))[:3])
        notices.append(f"部分来源缺少采集时间，无法确认是否最新：{titles}")
    return f"{answer}\n\n数据新鲜度提示：{'；'.join(notices)}"


@lru_cache(maxsize=1)
def get_vector_store() -> ChunkVectorStore:
    return ChunkVectorStore()


@lru_cache(maxsize=1)
def get_bm25_retriever() -> BM25Retriever:
    chunks_path = Path(__file__).resolve().parents[3] / "data" / "processed" / "chunks.jsonl"
    return BM25Retriever(chunks_path)


def _keyword_search(query: str, limit: int = 5) -> list[dict[str, Any]]:
    chunks_path = Path(__file__).resolve().parents[3] / "data" / "processed" / "chunks.jsonl"
    if not chunks_path.exists():
        return []
    chunks = [json.loads(line) for line in chunks_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    terms = _query_terms(query)
    scored = []
    for chunk in chunks:
        haystack = f"{chunk.get('title', '')}\n{chunk.get('content', '')}"
        score = sum(1 for term in terms if term and term in haystack)
        if score <= 0:
            continue
        scored.append(
            {
                "id": chunk["id"],
                "score": min(0.99, 0.72 + score * 0.08),
                "document_id": chunk["document_id"],
                "chunk_index": chunk["chunk_index"],
                "title": chunk["title"],
                "source_url": chunk["source_url"],
                "source_site": chunk["source_site"],
                "doc_type": chunk["doc_type"],
                "content": chunk["content"],
                "metadata": chunk.get("metadata", {}),
            }
        )
    return sorted(scored, key=lambda item: item["score"], reverse=True)[:limit]


def _query_terms(query: str) -> list[str]:
    domain_terms = [
        "继续教育",
        "硕士研究生",
        "本科",
        "校园卡",
        "校园网",
        "宿舍",
        "报到",
        "接站",
        "缴费",
        "自助报到",
        "安全",
        "学制",
        "最长修读年限",
        "学习年限",
        "入学资格",
        "复查",
        "学籍身份信息",
        "统一身份认证账号",
        "资源聚合平台",
        "VPN",
    ]
    terms = [term for term in domain_terms if term in query]
    terms.extend([part for part in query.replace("？", "").replace("?", "").split() if len(part) >= 2])
    return list(dict.fromkeys(terms))
