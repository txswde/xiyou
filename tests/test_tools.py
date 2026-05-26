from backend.app.tools.knowledge_tools import get_eval_summary, get_knowledge_stats, guide_procedure


def test_knowledge_stats_tool() -> None:
    stats = get_knowledge_stats()

    assert stats["documents"] >= 1
    assert stats["chunks"] >= 1


def test_eval_summary_tool() -> None:
    summary = get_eval_summary()

    assert summary["total"] >= 1
    assert 0 <= summary["source_hit_rate"] <= 1


def test_guide_tool_matches_campus_card() -> None:
    result = guide_procedure("我要办理校园卡")

    assert result["matched"] is True
    assert "校园卡" in result["answer"]
