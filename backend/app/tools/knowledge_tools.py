from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.rag.service import RagService

ROOT = Path(__file__).resolve().parents[3]


def search_knowledge(query: str, limit: int = 5) -> list[dict[str, Any]]:
    service = RagService()
    return service.search(query=query, limit=limit)


def answer_with_rag(query: str, limit: int = 5) -> dict[str, Any]:
    service = RagService()
    answer, citations, used_llm = service.answer(query=query, limit=limit)
    return {
        "answer": answer,
        "citations": citations,
        "used_llm": used_llm,
    }


def get_knowledge_stats() -> dict[str, Any]:
    processed_dir = ROOT / "data" / "processed"
    documents = _read_jsonl(processed_dir / "documents.jsonl")
    corpus = _read_jsonl(processed_dir / "corpus.jsonl")
    chunks = _read_jsonl(processed_dir / "chunks.jsonl")
    return {
        "documents": len(documents),
        "corpus_items": len(corpus),
        "chunks": len(chunks),
        "sources": [
            {
                "title": item.get("title", ""),
                "source_url": item.get("source_url", ""),
                "doc_type": item.get("doc_type", ""),
                "content_length": len(item.get("content", "")),
            }
            for item in corpus
        ],
    }


def get_eval_summary() -> dict[str, Any]:
    path = ROOT / "data" / "eval" / "results.jsonl"
    rows = _read_jsonl(path)
    total = len(rows)
    source_hits = sum(1 for item in rows if item.get("source_hit"))
    keyword_hits = sum(1 for item in rows if item.get("keyword_hit"))
    return {
        "total": total,
        "source_hit_rate": source_hits / total if total else 0,
        "keyword_hit_rate": keyword_hits / total if total else 0,
        "failed": [
            item
            for item in rows
            if not item.get("source_hit") or not item.get("keyword_hit")
        ],
    }


def guide_procedure(query: str) -> dict[str, Any]:
    procedures = json.loads((ROOT / "data" / "procedures" / "procedures.json").read_text(encoding="utf-8"))
    matches = sorted(
        ((_match_score(query, procedure), procedure) for procedure in procedures),
        key=lambda item: item[0],
        reverse=True,
    )
    score, procedure = matches[0]
    if score <= 0:
        return {"matched": False, "answer": "未匹配到明确导办事项。", "procedure": None}
    return {"matched": True, "answer": _format_procedure_answer(procedure), "procedure": procedure}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _match_score(query: str, procedure: dict[str, Any]) -> int:
    score = 0
    query_lower = query.lower()
    for field in ("name", "category", "target_user"):
        value = str(procedure.get(field, "")).lower()
        if value and value in query_lower:
            score += 3
    for keyword in procedure.get("keywords", []):
        if keyword.lower() in query_lower:
            score += 2
    return score


def _format_procedure_answer(procedure: dict[str, Any]) -> str:
    lines = [
        f"事项：{procedure['name']}",
        f"适用对象：{procedure['target_user']}",
        f"说明：{procedure['description']}",
        "",
        "办理步骤：",
    ]
    for step in procedure.get("steps", []):
        materials = "、".join(step.get("materials") or ["无特殊材料"])
        lines.append(f"{step['order']}. {step['title']}")
        lines.append(f"   地点：{step.get('location', '以官方通知为准')}")
        lines.append(f"   材料：{materials}")
        lines.append(f"   注意：{step.get('note', '以官方通知为准')}")
    lines.extend(["", f"参考依据：{procedure.get('source_hint', '学校官方通知')}"])
    return "\n".join(lines)
