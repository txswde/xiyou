from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any


class BM25Retriever:
    def __init__(self, chunks_path: Path, k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks_path = chunks_path
        self.k1 = k1
        self.b = b
        self.documents = _read_jsonl(chunks_path)
        self.tokenized = [_tokenize(f"{item.get('title', '')} {item.get('content', '')}") for item in self.documents]
        self.doc_freq = self._doc_freq()
        self.avg_doc_len = sum(len(tokens) for tokens in self.tokenized) / len(self.tokenized) if self.tokenized else 0

    def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        query_terms = _tokenize(query)
        scored = []
        for item, tokens in zip(self.documents, self.tokenized, strict=True):
            score = self._score(query_terms, tokens)
            if score <= 0:
                continue
            scored.append(_to_result(item, score))
        return sorted(scored, key=lambda row: row["score"], reverse=True)[:limit]

    def _doc_freq(self) -> dict[str, int]:
        freq: dict[str, int] = {}
        for tokens in self.tokenized:
            for token in set(tokens):
                freq[token] = freq.get(token, 0) + 1
        return freq

    def _score(self, query_terms: list[str], doc_terms: list[str]) -> float:
        if not query_terms or not doc_terms:
            return 0.0
        frequencies = Counter(doc_terms)
        doc_len = len(doc_terms)
        total_docs = len(self.tokenized)
        score = 0.0
        for term in query_terms:
            if term not in frequencies:
                continue
            df = self.doc_freq.get(term, 0)
            idf = math.log(1 + (total_docs - df + 0.5) / (df + 0.5))
            tf = frequencies[term]
            denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / max(self.avg_doc_len, 1))
            score += idf * (tf * (self.k1 + 1)) / denominator
        return score


def _tokenize(text: str) -> list[str]:
    lowered = text.lower()
    latin = re.findall(r"[a-z0-9]+", lowered)
    chinese = re.findall(r"[\u4e00-\u9fff]", lowered)
    compact = re.sub(r"\s+", "", lowered)
    bigrams = [
        compact[index : index + 2]
        for index in range(max(len(compact) - 1, 0))
        if re.search(r"[\u4e00-\u9fff]", compact[index : index + 2])
    ]
    domain_terms = [
        "继续教育",
        "硕士研究生",
        "校园网",
        "校园卡",
        "统一身份认证",
        "资源聚合平台",
        "最长修读年限",
        "学籍身份信息",
        "自助报到",
    ]
    terms = [term for term in domain_terms if term in text]
    return latin + chinese + bigrams + terms


def _to_result(item: dict[str, Any], score: float) -> dict[str, Any]:
    return {
        "id": item["id"],
        "score": score,
        "bm25_score": score,
        "document_id": item["document_id"],
        "chunk_index": item["chunk_index"],
        "title": item["title"],
        "source_url": item["source_url"],
        "source_site": item["source_site"],
        "doc_type": item["doc_type"],
        "content": item["content"],
        "metadata": item.get("metadata", {}),
    }


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
