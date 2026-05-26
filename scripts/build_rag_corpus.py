import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.document.cleaner import clean_text  # noqa: E402
from backend.app.rag.splitter import split_text_with_metadata  # noqa: E402


def main() -> None:
    processed_dir = ROOT / "data" / "processed"
    source_path = processed_dir / "documents.jsonl"
    corpus_path = processed_dir / "corpus.jsonl"
    chunks_path = processed_dir / "chunks.jsonl"

    documents = _read_jsonl(source_path)
    fallback_crawled_at = datetime.fromtimestamp(source_path.stat().st_mtime, tz=timezone.utc).isoformat()
    corpus_items = _flatten_documents(documents, fallback_crawled_at=fallback_crawled_at)
    _write_jsonl(corpus_path, corpus_items)

    chunks = []
    for item in corpus_items:
        for index, chunk in enumerate(split_text_with_metadata(item["content"])):
            metadata = {
                **item.get("metadata", {}),
                **chunk.metadata,
            }
            chunk_id = _stable_id(f"{item['id']}:{index}:{chunk.content[:80]}")
            chunks.append(
                {
                    "id": chunk_id,
                    "document_id": item["id"],
                    "chunk_index": index,
                    "title": item["title"],
                    "source_url": item["source_url"],
                    "source_site": item["source_site"],
                    "doc_type": item["doc_type"],
                    "content": chunk.content,
                    "metadata": metadata,
                }
            )

    _write_jsonl(chunks_path, chunks)
    print(f"corpus items: {len(corpus_items)}")
    print(f"chunks: {len(chunks)}")
    print(corpus_path)
    print(chunks_path)


def _flatten_documents(documents: list[dict[str, Any]], fallback_crawled_at: str) -> list[dict[str, Any]]:
    items = []
    for document in documents:
        document_title = clean_text(document.get("title", ""))
        document_content = clean_text(document.get("content", ""))
        document_metadata = _freshness_metadata(
            document.get("metadata", {}),
            content=document_content,
            fallback_crawled_at=fallback_crawled_at,
            title=document_title,
            source_url=document.get("source_url", ""),
        )
        if document_content:
            items.append(
                {
                    "id": document["id"],
                    "title": document_title,
                    "source_url": document["source_url"],
                    "source_site": document["source_site"],
                    "doc_type": document["doc_type"],
                    "content": document_content,
                    "metadata": {
                        **document.get("metadata", {}),
                        **document_metadata,
                    },
                }
            )

        for attachment in document.get("attachments", []):
            content = clean_text(attachment.get("content") or "")
            if not content:
                continue
            attachment_title = clean_text(attachment.get("name", ""))
            attachment_id = _stable_id(attachment["url"])
            attachment_metadata = _freshness_metadata(
                document.get("metadata", {}),
                content=content,
                fallback_crawled_at=fallback_crawled_at,
                title=attachment_title,
                source_url=attachment.get("url", ""),
            )
            items.append(
                {
                    "id": attachment_id,
                    "title": attachment_title,
                    "source_url": attachment["url"],
                    "source_site": document["source_site"],
                    "doc_type": attachment.get("doc_type") or "file",
                    "content": content,
                    "metadata": {
                        "parent_id": document["id"],
                        "parent_title": document["title"],
                        "local_path": attachment.get("local_path"),
                        "image_refs": attachment.get("image_refs", []),
                        **attachment_metadata,
                    },
                }
            )
    return items


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def _stable_id(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _freshness_metadata(
    metadata: dict[str, Any],
    *,
    content: str,
    fallback_crawled_at: str,
    title: str,
    source_url: str,
) -> dict[str, Any]:
    return {
        "crawled_at": metadata.get("crawled_at") or fallback_crawled_at,
        "content_hash": metadata.get("content_hash") or _stable_id(content),
        "ttl_days": int(metadata.get("ttl_days") or _ttl_days_for(title, source_url)),
    }


def _ttl_days_for(title: str, source_url: str) -> int:
    text = f"{title}\n{source_url}"
    if any(term in text for term in ("通知", "公告", "报到", "新生", "活动")):
        return 3
    if any(term in text for term in ("VPN", "校园网", "资源平台", "统一身份认证")):
        return 7
    if any(term in text for term in ("学籍", "管理办法", "学制")):
        return 30
    return 7


if __name__ == "__main__":
    main()
