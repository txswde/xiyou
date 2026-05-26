from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import chromadb

from backend.app.core.config import settings
from backend.app.rag.embedding import get_embedding_provider


class ChunkVectorStore:
    def __init__(self) -> None:
        self.embedding = get_embedding_provider()
        self.client = chromadb.PersistentClient(path=settings.chroma_path)
        self.collection_name = settings.chroma_collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def reset_collection(self) -> None:
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def index_chunks(self, chunks_path: Path, batch_size: int = 10, reset: bool = True) -> int:
        if reset:
            self.reset_collection()
        chunks = _read_jsonl(chunks_path)
        total = 0
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            vectors = self.embedding.embed_documents([item["content"] for item in batch])
            self.collection.upsert(
                ids=[item["id"] for item in batch],
                embeddings=vectors,
                documents=[item["content"] for item in batch],
                metadatas=[_metadata(item) for item in batch],
            )
            total += len(batch)
        return total

    def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        vector = self.embedding.embed_query(query)
        result = self.collection.query(
            query_embeddings=[vector],
            n_results=limit,
            include=["documents", "metadatas", "distances"],
        )

        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        rows = []
        for item_id, content, metadata, distance in zip(ids, documents, metadatas, distances, strict=False):
            score = 1.0 - float(distance)
            rows.append(
                {
                    "id": item_id,
                    "score": score,
                    "content": content,
                    "document_id": metadata.get("document_id", ""),
                    "chunk_index": int(metadata.get("chunk_index", 0)),
                    "title": metadata.get("title", ""),
                    "source_url": metadata.get("source_url", ""),
                    "source_site": metadata.get("source_site", ""),
                    "doc_type": metadata.get("doc_type", ""),
                    "metadata": json.loads(metadata.get("metadata_json", "{}")),
                }
            )
        return rows


def _metadata(item: dict[str, Any]) -> dict[str, str | int | float | bool]:
    return {
        "document_id": item["document_id"],
        "chunk_index": item["chunk_index"],
        "title": item["title"],
        "source_url": item["source_url"],
        "source_site": item["source_site"],
        "doc_type": item["doc_type"],
        "metadata_json": json.dumps(item.get("metadata", {}), ensure_ascii=False),
    }


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
