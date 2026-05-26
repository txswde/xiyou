from __future__ import annotations

import re


class LightweightReranker:
    def rerank(self, query: str, candidates: list[dict], limit: int) -> list[dict]:
        terms = _query_terms(query)
        reranked = []
        for item in candidates:
            base_score = float(item.get("score", 0))
            title = item.get("title", "")
            content = item.get("content", "")
            title_hits = sum(1 for term in terms if term in title)
            content_hits = sum(1 for term in terms if term in content)
            exact_bonus = 0.15 if query.replace("？", "").replace("?", "") in content else 0
            rerank_score = base_score * 0.65 + title_hits * 0.18 + content_hits * 0.08 + exact_bonus
            updated = dict(item)
            updated["rerank_score"] = rerank_score
            updated["score"] = rerank_score
            updated["rerank_signals"] = {
                "title_hits": title_hits,
                "content_hits": content_hits,
                "terms": terms,
            }
            reranked.append(updated)
        return sorted(reranked, key=lambda item: item["rerank_score"], reverse=True)[:limit]


def _query_terms(query: str) -> list[str]:
    domain_terms = [
        "继续教育",
        "硕士研究生",
        "本科",
        "校园卡",
        "校园网",
        "宿舍",
        "报到",
        "接站",
        "缴费",
        "自助报到",
        "安全",
        "公众号",
        "长安校区",
        "学制",
        "最长修读年限",
        "学习年限",
        "入学资格",
        "复查",
        "学籍身份信息",
        "统一身份认证账号",
        "资源聚合平台",
        "奖学金",
        "评优",
        "违纪处分",
        "心理咨询",
        "校园邮箱",
        "一网通办",
    ]
    terms = [term for term in domain_terms if term in query]
    cleaned = re.sub(r"[，。？！、,.!?]", " ", query)
    terms.extend([part for part in cleaned.split() if len(part) >= 2])
    return list(dict.fromkeys(terms))
