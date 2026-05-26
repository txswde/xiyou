from backend.app.rag.splitter import split_text, split_text_with_metadata


def test_structure_aware_splitter_keeps_section_metadata() -> None:
    text = """一、报到时间
本科新生应按学校通知时间报到。

二、校园网 VPN
校外访问资源需要使用统一身份认证账号登录 VPN。
"""

    chunks = split_text_with_metadata(text, chunk_size=80, overlap=10)

    assert len(chunks) == 1
    assert chunks[0].metadata["section_title"] == "报到时间"
    assert chunks[0].metadata["section_path"] == "报到时间 > 校园网 VPN"
    assert chunks[0].metadata["chunk_type"] == "section"
    assert "统一身份认证账号" in chunks[0].content


def test_split_text_keeps_backward_compatible_string_output() -> None:
    chunks = split_text("一、报到时间\n本科新生报到。", chunk_size=80, overlap=10)

    assert chunks == ["一、报到时间\n本科新生报到。"]
