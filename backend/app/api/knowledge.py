import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Query

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])

ROOT = Path(__file__).resolve().parents[3]
PROCESSED_DIR = ROOT / "data" / "processed"


@router.get("/stats")
def knowledge_stats() -> dict[str, Any]:
    documents = _read_jsonl(PROCESSED_DIR / "documents.jsonl")
    corpus = _read_jsonl(PROCESSED_DIR / "corpus.jsonl")
    chunks = _read_jsonl(PROCESSED_DIR / "chunks.jsonl")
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


@router.get("/chunks")
def list_chunks(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
    chunks = _read_jsonl(PROCESSED_DIR / "chunks.jsonl")
    return {
        "total": len(chunks),
        "items": [
            {
                "id": item.get("id", ""),
                "title": item.get("title", ""),
                "chunk_index": item.get("chunk_index", 0),
                "source_url": item.get("source_url", ""),
                "content": item.get("content", ""),
            }
            for item in chunks[:limit]
        ],
    }


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
