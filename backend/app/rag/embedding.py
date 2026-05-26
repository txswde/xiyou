from __future__ import annotations

import hashlib
import math
import re

from openai import OpenAI

from backend.app.core.config import settings


class HashEmbedding:
    """Deterministic local embedding for MVP demos.

    It keeps the RAG pipeline runnable without a model server. Replace this
    class with bge-m3 or another production embedding provider later.
    """

    def __init__(self, dim: int | None = None) -> None:
        self.dim = dim or settings.embedding_dim

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        for token in _tokens(text):
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "big")
            index = value % self.dim
            sign = 1.0 if (value >> 8) % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(item * item for item in vector))
        if norm == 0:
            return vector
        return [item / norm for item in vector]


def _tokens(text: str) -> list[str]:
    normalized = re.sub(r"\s+", "", text.lower())
    tokens = re.findall(r"[a-z0-9]+", normalized)
    chinese = re.findall(r"[\u4e00-\u9fff]", normalized)
    grams = [normalized[index : index + 2] for index in range(max(len(normalized) - 1, 0))]
    return tokens + chinese + grams


class DashScopeEmbedding:
    def __init__(self) -> None:
        api_key = settings.embedding_api_key or settings.qwen_api_key
        if not api_key:
            raise RuntimeError("QWEN_API_KEY or EMBEDDING_API_KEY is not configured")
        base_url = settings.embedding_base_url or settings.debug_api_url
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = settings.embedding_model

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        response = self.client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in response.data]


def get_embedding_provider() -> DashScopeEmbedding | HashEmbedding:
    if settings.embedding_api_key or settings.qwen_api_key:
        return DashScopeEmbedding()
    return HashEmbedding()
