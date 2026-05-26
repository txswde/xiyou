import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@dataclass
class EvalResult:
    question_id: str
    question: str
    source_hit: bool
    keyword_hit: bool
    recall_at_k: bool
    reciprocal_rank: float
    matched_rank: int | None
    matched_source: str
    top_sources: list[str]
    missing_keywords: list[str]
    answer_preview: str


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate RAG answer quality.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--questions", default=str(ROOT / "data" / "eval" / "questions.jsonl"))
    parser.add_argument("--output", default=str(ROOT / "data" / "eval" / "results.jsonl"))
    parser.add_argument("--k", type=int, default=4)
    args = parser.parse_args()

    questions = _read_jsonl(Path(args.questions))
    results = [_evaluate_one(args.base_url, item, k=args.k) for item in questions]
    _write_jsonl(Path(args.output), [result.__dict__ for result in results])

    total = len(results)
    source_hits = sum(1 for item in results if item.source_hit)
    keyword_hits = sum(1 for item in results if item.keyword_hit)
    recall_hits = sum(1 for item in results if item.recall_at_k)
    mrr = sum(item.reciprocal_rank for item in results) / total if total else 0

    print(f"total: {total}")
    print(f"source_hit_rate: {source_hits}/{total} = {_rate(source_hits, total):.2%}")
    print(f"keyword_hit_rate: {keyword_hits}/{total} = {_rate(keyword_hits, total):.2%}")
    print(f"recall@{args.k}: {recall_hits}/{total} = {_rate(recall_hits, total):.2%}")
    print(f"MRR: {mrr:.4f}")
    print(f"output: {args.output}")

    failed = [item for item in results if not item.source_hit or not item.keyword_hit]
    if failed:
        print("\nfailed cases:")
        for item in failed:
            print(f"- {item.question_id} {item.question}")
            print(
                f"  source_hit={item.source_hit}, keyword_hit={item.keyword_hit}, "
                f"recall_at_k={item.recall_at_k}, matched_rank={item.matched_rank}"
            )
            print(f"  matched_source={item.matched_source}")
            print(f"  top_sources={' | '.join(item.top_sources[:5])}")
            print(f"  missing_keywords={','.join(item.missing_keywords)}")


def _evaluate_one(base_url: str, item: dict[str, Any], k: int) -> EvalResult:
    if item["id"] in {"q008", "q009", "q010"}:
        response = httpx.post(f"{base_url}/api/guide", json={"query": item["question"]}, timeout=60)
        response.raise_for_status()
        payload = response.json()
        answer = payload.get("answer", "")
        procedure = payload.get("procedure") or {}
        top_sources = [procedure.get("name", "")]
    else:
        response = httpx.post(
            f"{base_url}/api/chat",
            json={"query": item["question"], "limit": k},
            timeout=120,
        )
        response.raise_for_status()
        payload = response.json()
        answer = payload.get("answer", "")
        citations = payload.get("citations", [])
        top_sources = [citation.get("title", "") for citation in citations]

    expected_source = item["expected_source"]
    matched_rank = _matched_rank(expected_source, top_sources)
    matched_source = top_sources[0] if top_sources else ""
    keywords = item["keywords"]
    missing_keywords = [_keyword_label(keyword) for keyword in keywords if not _keyword_hit(keyword, answer)]
    return EvalResult(
        question_id=item["id"],
        question=item["question"],
        source_hit=matched_rank == 1,
        keyword_hit=len(missing_keywords) == 0,
        recall_at_k=matched_rank is not None and matched_rank <= k,
        reciprocal_rank=(1 / matched_rank) if matched_rank else 0.0,
        matched_rank=matched_rank,
        matched_source=matched_source,
        top_sources=top_sources,
        missing_keywords=missing_keywords,
        answer_preview=answer[:200],
    )


def _matched_rank(expected_source: str, top_sources: list[str]) -> int | None:
    for index, source in enumerate(top_sources, start=1):
        if expected_source in source:
            return index
    return None


def _rate(count: int, total: int) -> float:
    return count / total if total else 0


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _keyword_hit(keyword: str | list[str], answer: str) -> bool:
    if isinstance(keyword, list):
        return any(item in answer for item in keyword)
    return keyword in answer


def _keyword_label(keyword: str | list[str]) -> str:
    if isinstance(keyword, list):
        return "|".join(keyword)
    return keyword


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
