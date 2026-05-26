from __future__ import annotations

import base64
import hashlib
from pathlib import Path
from typing import Any

import fitz
from openai import OpenAI

from backend.app.core.config import settings


def extract_pdf_images_with_descriptions(pdf_path: Path, output_dir: Path) -> list[dict[str, Any]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    image_refs: list[dict[str, Any]] = []
    with fitz.open(pdf_path) as doc:
        for page_index, page in enumerate(doc, start=1):
            for image_index, image in enumerate(page.get_images(full=True), start=1):
                xref = image[0]
                extracted = doc.extract_image(xref)
                image_bytes = extracted["image"]
                ext = extracted.get("ext", "png")
                image_id = _stable_id(f"{pdf_path}:{page_index}:{image_index}:{len(image_bytes)}")
                image_path = output_dir / f"{image_id}.{ext}"
                image_path.write_bytes(image_bytes)
                description = describe_image(image_path)
                image_refs.append(
                    {
                        "id": image_id,
                        "page": page_index,
                        "image_index": image_index,
                        "path": str(image_path),
                        "description": description,
                    }
                )
    return image_refs


def describe_image(image_path: Path) -> str:
    if not settings.multimodal_enabled:
        return ""
    api_key = settings.vlm_api_key or settings.qwen_api_key
    if not api_key:
        return ""

    image_bytes = image_path.read_bytes()
    data_url = f"data:{_mime_type(image_path)};base64,{base64.b64encode(image_bytes).decode('ascii')}"
    client = OpenAI(api_key=api_key, base_url=settings.vlm_base_url)
    response = client.chat.completions.create(
        model=settings.vlm_model,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请用中文简要描述这张文档图片中的关键信息，重点提取流程、表格、地点、账号、网址、时间等可检索信息。",
                    },
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
        temperature=0,
    )
    return response.choices[0].message.content or ""


def _mime_type(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if suffix == ".webp":
        return "image/webp"
    return "image/png"


def _stable_id(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:20]
