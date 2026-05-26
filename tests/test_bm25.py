import json
from pathlib import Path

from backend.app.rag.bm25 import BM25Retriever


def test_bm25_retrieves_domain_specific_chunk(tmp_path: Path) -> None:
    chunks = [
        {
            "id": "a",
            "document_id": "doc-a",
            "chunk_index": 0,
            "title": "本科新生入学指南",
            "source_url": "https://example.com/a",
            "source_site": "example.com",
            "doc_type": "pdf",
            "content": "本科新生报到时间为8月31日。",
            "metadata": {},
        },
        {
            "id": "b",
            "document_id": "doc-b",
            "chunk_index": 0,
            "title": "校园网VPN服务使用说明",
            "source_url": "https://example.com/b",
            "source_site": "example.com",
            "doc_type": "pdf",
            "content": "VPN登录账号为统一身份认证账号。",
            "metadata": {},
        },
    ]
    path = tmp_path / "chunks.jsonl"
    path.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in chunks), encoding="utf-8")

    retriever = BM25Retriever(path)
    results = retriever.search("VPN需要什么账号", limit=1)

    assert results[0]["id"] == "b"
    assert results[0]["bm25_score"] > 0
