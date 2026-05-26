from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class Chunk:
    content: str
    metadata: dict[str, Any]


HEADING_PATTERNS = (
    re.compile(r"^[一二三四五六七八九十]+[、.．]\s*(?P<title>.+)$"),
    re.compile(r"^第[一二三四五六七八九十\d]+[章节条]\s*(?P<title>.*)$"),
    re.compile(r"^[（(][一二三四五六七八九十\d]+[）)]\s*(?P<title>.+)$"),
    re.compile(r"^\d+[.、．]\s*(?P<title>.+)$"),
)

KEY_HEADING_TERMS = (
    "报到",
    "缴费",
    "校园卡",
    "校园网",
    "VPN",
    "学籍",
    "宿舍",
    "图书馆",
    "材料",
    "时间",
    "地点",
    "注意事项",
    "联系方式",
    "统一身份认证",
    "资源平台",
)


def split_text(text: str, chunk_size: int = 520, overlap: int = 80) -> list[str]:
    return [chunk.content for chunk in split_text_with_metadata(text, chunk_size=chunk_size, overlap=overlap)]


def split_text_with_metadata(text: str, chunk_size: int = 520, overlap: int = 80) -> list[Chunk]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    sections = _merge_small_sections(_split_sections(text), max_size=chunk_size)
    chunks: list[Chunk] = []
    for section_index, section in enumerate(sections):
        section_title = section["title"]
        section_path = section["path"]
        section_text = section["content"]
        chunk_type = "section" if section_title else "body"

        for local_index, content in enumerate(_split_section_text(section_text, chunk_size, overlap)):
            chunks.append(
                Chunk(
                    content=content,
                    metadata={
                        "section_title": section_title,
                        "section_path": section_path,
                        "section_index": section_index,
                        "section_chunk_index": local_index,
                        "chunk_type": chunk_type if local_index == 0 else "section_continuation",
                    },
                )
            )
    return chunks


def _split_sections(text: str) -> list[dict[str, str]]:
    paragraphs = [part.strip() for part in re.split(r"\n{2,}|\n", text) if part.strip()]
    if not paragraphs:
        return []

    sections: list[dict[str, str]] = []
    current_title = ""
    current_parts: list[str] = []

    for paragraph in paragraphs:
        heading = _heading_title(paragraph)
        if heading and current_parts:
            sections.append(_section(current_title, current_parts))
            current_title = heading
            current_parts = [paragraph]
        elif heading:
            current_title = heading
            current_parts = [paragraph]
        else:
            current_parts.append(paragraph)

    if current_parts:
        sections.append(_section(current_title, current_parts))

    return sections


def _section(title: str, parts: list[str]) -> dict[str, str]:
    content = "\n".join(parts).strip()
    return {
        "title": title,
        "path": title,
        "content": content,
    }


def _merge_small_sections(sections: list[dict[str, str]], max_size: int) -> list[dict[str, str]]:
    merged: list[dict[str, str]] = []
    current: dict[str, str] | None = None

    for section in sections:
        if current is None:
            current = dict(section)
            continue

        candidate_content = f"{current['content']}\n{section['content']}".strip()
        if len(candidate_content) <= max_size:
            titles = [title for title in (current.get("title"), section.get("title")) if title]
            current = {
                "title": current.get("title") or section.get("title", ""),
                "path": " > ".join(titles[:4]),
                "content": candidate_content,
            }
        else:
            merged.append(current)
            current = dict(section)

    if current is not None:
        merged.append(current)
    return merged


def _heading_title(paragraph: str) -> str:
    compact = paragraph.strip()
    if len(compact) > 80:
        return ""
    for pattern in HEADING_PATTERNS:
        match = pattern.match(compact)
        if match:
            title = match.groupdict().get("title") or compact
            return title.strip() or compact
    if (
        any(term in compact for term in KEY_HEADING_TERMS)
        and len(compact) <= 24
        and not re.search(r"[。！？；，,.!?;]$", compact)
    ):
        return compact
    return ""


def _split_section_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n{2,}|\n", text) if part.strip()]
    chunks: list[str] = []
    current = ""

    for paragraph in paragraphs:
        if len(paragraph) > chunk_size:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_long_text(paragraph, chunk_size, overlap))
            continue

        candidate = f"{current}\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            chunks.append(current)
            tail = _tail(current, overlap)
            current = f"{tail}\n{paragraph}".strip() if tail else paragraph

    if current:
        chunks.append(current)
    return chunks


def _split_long_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        start = max(end - overlap, start + 1)
    return [chunk for chunk in chunks if chunk]


def _tail(text: str, max_chars: int) -> str:
    if not text:
        return ""
    return text[-max_chars:].strip()
