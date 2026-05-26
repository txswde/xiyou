from __future__ import annotations

from pathlib import Path

import fitz
import pandas as pd
from docx import Document


def extract_file_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf_text(path)
    if suffix == ".docx":
        return extract_docx_text(path)
    if suffix in {".xlsx", ".xls"}:
        return extract_excel_text(path)
    return ""


def extract_pdf_text(path: Path) -> str:
    parts: list[str] = []
    with fitz.open(path) as doc:
        for page_index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if text:
                parts.append(f"[page={page_index}]\n{text}")
    return "\n\n".join(parts)


def extract_docx_text(path: Path) -> str:
    doc = Document(path)
    lines = [paragraph.text.strip() for paragraph in doc.paragraphs]
    return "\n".join(line for line in lines if line)


def extract_excel_text(path: Path) -> str:
    frames = pd.read_excel(path, sheet_name=None)
    parts: list[str] = []
    for sheet_name, frame in frames.items():
        frame = frame.dropna(how="all").dropna(axis=1, how="all")
        if frame.empty:
            continue
        parts.append(f"[sheet={sheet_name}]")
        parts.append(frame.astype(str).to_csv(index=False))
    return "\n".join(parts)
