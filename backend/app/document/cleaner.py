from __future__ import annotations

import re


def clean_text(text: str) -> str:
    text = repair_mojibake(text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines).strip()


def repair_mojibake(text: str) -> str:
    """Repair common UTF-8-as-Latin-1 mojibake without touching normal Chinese."""
    if not _looks_mojibake(text):
        return text
    candidates = [text]
    for encoding in ("latin1", "cp1252"):
        try:
            candidates.append(text.encode(encoding).decode("utf-8"))
        except UnicodeError:
            continue
    return min(candidates, key=_mojibake_score)


def _looks_mojibake(text: str) -> bool:
    if not text:
        return False
    markers = ("Ã", "Â", "â", "è", "é", "å", "æ", "ç", "ï¼", "ã€")
    marker_count = sum(text.count(marker) for marker in markers)
    chinese_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    return marker_count >= 3 and marker_count > chinese_count * 0.2


def _mojibake_score(text: str) -> int:
    markers = ("Ã", "Â", "â", "è", "é", "å", "æ", "ç", "ï¼", "ã€")
    return sum(text.count(marker) for marker in markers)
