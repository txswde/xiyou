from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Attachment:
    name: str
    url: str
    local_path: str | None = None
    content: str | None = None
    doc_type: str | None = None
    image_refs: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class CrawledDocument:
    id: str
    title: str
    source_url: str
    source_site: str
    doc_type: str
    content: str
    attachments: list[Attachment] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
