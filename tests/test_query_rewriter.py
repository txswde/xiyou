from backend.app.rag.query_rewriter import rewrite_query


def test_rewrite_query_keeps_original_first() -> None:
    variants = rewrite_query("校外使用 VPN 访问校园网资源需要什么账号？")

    assert variants[0] == "校外使用 VPN 访问校园网资源需要什么账号？"
    assert any("统一身份认证账号" in item for item in variants)


def test_rewrite_query_limits_variants() -> None:
    variants = rewrite_query("一网通办门户如何绑定校园邮箱？", max_variants=2)

    assert len(variants) == 2
    assert any("统一身份认证" in item for item in variants)
