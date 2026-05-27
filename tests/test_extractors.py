from backend.app.document.extractors import extract_file_text


def test_extract_markdown_text(tmp_path) -> None:
    path = tmp_path / "guide.md"
    path.write_text(
        """# 校园网 VPN 使用说明

- 校外访问需要使用 `统一身份认证账号`
- 入口：[VPN 平台](https://vpn.xupt.edu.cn)

```text
vpn.xupt.edu.cn
```
""",
        encoding="utf-8",
    )

    text = extract_file_text(path)

    assert "校园网 VPN 使用说明" in text
    assert "统一身份认证账号" in text
    assert "VPN 平台" in text
    assert "vpn.xupt.edu.cn" in text
    assert "[" not in text
