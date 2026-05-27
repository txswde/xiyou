from __future__ import annotations

import re


MAX_QUERY_VARIANTS = 3


REWRITE_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        ("vpn", "VPN", "校外", "远程访问"),
        "校外访问 校园网 VPN 统一身份认证账号 vpn.xupt.edu.cn 数字资源",
    ),
    (
        ("一网通办", "资源平台", "资源聚合", "数字资源"),
        "一网通办 资源聚合平台 统一身份认证 校园邮箱 数字资源 校外访问",
    ),
    (
        ("邮箱", "校园邮箱", "绑定邮箱"),
        "校园邮箱 一网通办 统一身份认证 账号绑定 邮箱绑定",
    ),
    (
        ("报到", "入学", "新生"),
        "新生入学 报到时间 报到地点 自助报到 缴费 材料 接站",
    ),
    (
        ("学籍", "复查", "入学资格"),
        "本科生学籍管理 入学资格复查 学籍身份信息 修改 变更",
    ),
    (
        ("学制", "修读年限", "最长修读"),
        "本科 标准学制 最长修读年限 学习年限 学分制",
    ),
    (
        ("奖学金", "评优", "奖励"),
        "奖学金 评定 奖励 评优 实施办法 学生工作",
    ),
)


def rewrite_query(query: str, max_variants: int = MAX_QUERY_VARIANTS) -> list[str]:
    """Return deterministic retrieval query variants without calling an LLM."""
    normalized = _normalize_query(query)
    variants = [normalized]

    for triggers, expansion in REWRITE_RULES:
        if any(trigger in query for trigger in triggers):
            variants.append(f"{normalized} {expansion}")

    compact = _compact_query(normalized)
    if compact and compact != normalized:
        variants.append(compact)

    return _unique(variants)[:max_variants]


def _normalize_query(query: str) -> str:
    return re.sub(r"\s+", " ", query).strip()


def _compact_query(query: str) -> str:
    return re.sub(r"[，。？！、,.!?]", " ", query).strip()


def _unique(items: list[str]) -> list[str]:
    result = []
    seen = set()
    for item in items:
        value = item.strip()
        if not value or value in seen:
            continue
        result.append(value)
        seen.add(value)
    return result
