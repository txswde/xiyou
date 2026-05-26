from __future__ import annotations

from langchain_core.documents import Document

from backend.app.rag.service import RagService


class LangChainRagAdapter:
    """Expose the existing RAG service through a LangChain-style adapter."""

    def __init__(self) -> None:
        self.service = RagService()

    def get_relevant_documents(self, query: str, limit: int = 5) -> list[Document]:
        results = self.service.search(query=query, limit=limit)
        return [
            Document(
                page_content=item["content"],
                metadata={
                    "id": item["id"],
                    "title": item["title"],
                    "source_url": item["source_url"],
                    "source_site": item["source_site"],
                    "score": item.get("score"),
                    "rrf_score": item.get("rrf_score"),
                    "cross_encoder_score": item.get("cross_encoder_score"),
                    "image_refs": item.get("metadata", {}).get("image_refs", []),
                },
            )
            for item in results
        ]

    def invoke(self, query: str, limit: int = 5) -> dict:
        answer, citations, used_llm = self.service.answer(query=query, limit=limit)
        return {
            "answer": answer,
            "documents": self.get_relevant_documents(query=query, limit=limit),
            "citations": citations,
            "used_llm": used_llm,
        }
