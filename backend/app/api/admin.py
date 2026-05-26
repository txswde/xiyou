import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from backend.app.freshness.checker import check_corpus_freshness

router = APIRouter(prefix="/api/admin", tags=["admin"])

ROOT = Path(__file__).resolve().parents[3]
PYTHON = sys.executable


@router.post("/crawl")
def crawl_sources() -> dict[str, Any]:
    return _run_script("scripts/crawl_xupt_sources.py")


@router.post("/build-corpus")
def build_corpus() -> dict[str, Any]:
    return _run_script("scripts/build_rag_corpus.py")


@router.post("/index")
def index_chunks() -> dict[str, Any]:
    return _run_script("scripts/index_chunks_to_chroma.py")


@router.post("/eval")
def run_eval() -> dict[str, Any]:
    return _run_script("scripts/eval_rag.py")


@router.post("/check-freshness")
def check_freshness() -> dict[str, Any]:
    return check_corpus_freshness()


@router.post("/refresh-sources")
def refresh_sources() -> dict[str, Any]:
    steps = [
        ("crawl", "scripts/crawl_xupt_sources.py"),
        ("build_corpus", "scripts/build_rag_corpus.py"),
        ("index", "scripts/index_chunks_to_chroma.py"),
    ]
    results = []
    for name, script in steps:
        result = _run_script(script, timeout=600)
        results.append({"step": name, **result})
        if not result["ok"]:
            return {"ok": False, "results": results}
    return {"ok": True, "results": results}


@router.get("/eval-results")
def eval_results() -> dict[str, Any]:
    path = ROOT / "data" / "eval" / "results.jsonl"
    if not path.exists():
        return {"total": 0, "source_hit_rate": 0, "keyword_hit_rate": 0, "items": []}

    items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for item in items:
        if "recall_at_k" not in item:
            item["recall_at_k"] = bool(item.get("source_hit"))
        if "reciprocal_rank" not in item:
            item["reciprocal_rank"] = 1.0 if item.get("source_hit") else 0.0
        if "matched_rank" not in item:
            item["matched_rank"] = 1 if item.get("source_hit") else None
        if "top_sources" not in item:
            item["top_sources"] = [item.get("matched_source", "")] if item.get("matched_source") else []
    total = len(items)
    source_hits = sum(1 for item in items if item.get("source_hit"))
    keyword_hits = sum(1 for item in items if item.get("keyword_hit"))
    recall_hits = sum(1 for item in items if item.get("recall_at_k"))
    mrr = sum(float(item.get("reciprocal_rank") or 0) for item in items) / total if total else 0
    return {
        "total": total,
        "source_hit_rate": source_hits / total if total else 0,
        "keyword_hit_rate": keyword_hits / total if total else 0,
        "recall_at_k": recall_hits / total if total else 0,
        "mrr": mrr,
        "items": items,
    }


@router.get("/traces")
def traces(limit: int = 20) -> dict[str, Any]:
    path = ROOT / "logs" / "traces.jsonl"
    if not path.exists():
        return {"total": 0, "items": []}
    items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {"total": len(items), "items": items[-limit:]}


def _run_script(relative_path: str, timeout: int = 300) -> dict[str, Any]:
    script = ROOT / relative_path
    if not script.exists():
        raise HTTPException(status_code=404, detail=f"script not found: {relative_path}")

    completed = subprocess.run(
        [PYTHON, str(script)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    return {
        "ok": completed.returncode == 0,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }
