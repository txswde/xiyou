from datetime import datetime, timedelta, timezone

from backend.app.freshness.checker import evaluate_metadata


def test_freshness_fresh_within_ttl() -> None:
    now = datetime(2026, 5, 26, tzinfo=timezone.utc)
    metadata = {
        "crawled_at": (now - timedelta(days=1)).isoformat(),
        "ttl_days": 7,
        "content_hash": "abc",
    }

    result = evaluate_metadata(metadata, checked_at=now)

    assert result["status"] == "fresh"
    assert result["reason"] == "within_ttl"
    assert result["content_hash"] == "abc"


def test_freshness_stale_after_ttl() -> None:
    now = datetime(2026, 5, 26, tzinfo=timezone.utc)
    metadata = {
        "crawled_at": (now - timedelta(days=8)).isoformat(),
        "ttl_days": 7,
    }

    result = evaluate_metadata(metadata, checked_at=now)

    assert result["status"] == "stale"
    assert result["reason"] == "ttl_expired"


def test_freshness_unknown_without_crawled_at() -> None:
    result = evaluate_metadata({}, checked_at=datetime(2026, 5, 26, tzinfo=timezone.utc))

    assert result["status"] == "unknown"
    assert result["reason"] == "missing_crawled_at"
