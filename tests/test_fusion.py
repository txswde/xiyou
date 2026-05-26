from backend.app.rag.fusion import rrf_fusion


def test_rrf_fusion_prefers_items_appearing_in_multiple_rankings() -> None:
    dense = [{"id": "a", "score": 0.9}, {"id": "b", "score": 0.8}]
    bm25 = [{"id": "b", "score": 12.0}, {"id": "c", "score": 9.0}]

    results = rrf_fusion([dense, bm25], limit=3, k=60)

    assert results[0]["id"] == "b"
    assert results[0]["rrf_score"] > results[1]["rrf_score"]
