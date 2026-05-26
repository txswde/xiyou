from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.core.config import settings

ROOT = Path(__file__).resolve().parents[3]
CORPUS_PATH = ROOT / "data" / "processed" / "corpus.jsonl"


def annotate_results(results: list[dict[str, Any]], now: datetime | None = None) -> list[dict[str, Any]]:
    checked_at = now or datetime.now(timezone.utc)
    for item in results:
        item["freshness"] = evaluate_metadata(item.get("metadata", {}), checked_at=checked_at)
    return results


def check_corpus_freshness(corpus_path: Path = CORPUS_PATH) -> dict[str, Any]:
    rows = _read_jsonl(corpus_path)
    checked_at = datetime.now(timezone.utc)
    items = []
    for row in rows:
        freshness = evaluate_metadata(row.get("metadata", {}), checked_at=checked_at)
        items.append(
            {
                "id": row.get("id", ""),
                "title": row.get("title", ""),
                "source_url": row.get("source_url", ""),
                "doc_type": row.get("doc_type", ""),
                "freshness": freshness,
            }
        )

    stale_count = sum(1 for item in items if item["freshness"]["status"] == "stale")
    unknown_count = sum(1 for item in items if item["freshness"]["status"] == "unknown")
    return {
        "checked_at": checked_at.isoformat(),
        "total": len(items),
        "fresh": len(items) - stale_count - unknown_count,
        "stale": stale_count,
        "unknown": unknown_count,
        "items": items,
    }


def evaluate_metadata(metadata: dict[str, Any], checked_at: datetime | None = None) -> dict[str, Any]:
    checked_at = checked_at or datetime.now(timezone.utc)
    crawled_at_raw = metadata.get("crawled_at")
    ttl_days = int(metadata.get("ttl_days") or settings.default_source_ttl_days)
    content_hash = metadata.get("content_hash", "")

    if not crawled_at_raw:
        return {
            "status": "unknown",
            "reason": "missing_crawled_at",
            "crawled_at": None,
            "ttl_days": ttl_days,
            "age_days": None,
            "content_hash": content_hash,
        }

    crawled_at = _parse_datetime(str(crawled_at_raw))
    if crawled_at is None:
        return {
            "status": "unknown",
            "reason": "invalid_crawled_at",
            "crawled_at": crawled_at_raw,
            "ttl_days": ttl_days,
            "age_days": None,
            "content_hash": content_hash,
        }

    age_days = max((checked_at - crawled_at).total_seconds() / 86400, 0)
    status = "stale" if age_days > ttl_days else "fresh"
    return {
        "status": status,
        "reason": "ttl_expired" if status == "stale" else "within_ttl",
        "crawled_at": crawled_at.isoformat(),
        "ttl_days": ttl_days,
        "age_days": round(age_days, 2),
        "content_hash": content_hash,
    }


def _parse_datetime(value: str) -> datetime | None:
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
