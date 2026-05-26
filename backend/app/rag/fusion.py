from __future__ import annotations


def rrf_fusion(result_lists: list[list[dict]], limit: int, k: int = 60) -> list[dict]:
    fused: dict[str, dict] = {}
    for results in result_lists:
        for rank, item in enumerate(results, start=1):
            item_id = item["id"]
            score = 1.0 / (k + rank)
            if item_id not in fused:
                fused[item_id] = dict(item)
                fused[item_id]["rrf_score"] = 0.0
                fused[item_id]["rank_sources"] = []
            fused[item_id]["rrf_score"] += score
            fused[item_id]["rank_sources"].append({"rank": rank, "score": item.get("score", 0)})

    rows = list(fused.values())
    for row in rows:
        row["score"] = row["rrf_score"]
    return sorted(rows, key=lambda item: item["rrf_score"], reverse=True)[:limit]
