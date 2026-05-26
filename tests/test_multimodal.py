from pathlib import Path

from backend.app.document import multimodal


def test_describe_image_returns_empty_when_disabled(monkeypatch, tmp_path: Path) -> None:
    image_path = tmp_path / "image.png"
    image_path.write_bytes(b"not-a-real-image")
    monkeypatch.setattr(multimodal.settings, "multimodal_enabled", False)

    assert multimodal.describe_image(image_path) == ""


def test_describe_image_returns_empty_without_api_key(monkeypatch, tmp_path: Path) -> None:
    image_path = tmp_path / "image.jpg"
    image_path.write_bytes(b"not-a-real-image")
    monkeypatch.setattr(multimodal.settings, "multimodal_enabled", True)
    monkeypatch.setattr(multimodal.settings, "vlm_api_key", "")
    monkeypatch.setattr(multimodal.settings, "qwen_api_key", "")

    assert multimodal.describe_image(image_path) == ""


def test_mime_type() -> None:
    assert multimodal._mime_type(Path("a.jpg")) == "image/jpeg"
    assert multimodal._mime_type(Path("a.webp")) == "image/webp"
    assert multimodal._mime_type(Path("a.png")) == "image/png"
