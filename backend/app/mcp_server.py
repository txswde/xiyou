from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from backend.app.tools.knowledge_tools import (
    answer_with_rag,
    get_eval_summary,
    get_knowledge_stats,
    guide_procedure,
    search_knowledge,
)

mcp = FastMCP("xiyou-manual")


@mcp.tool()
def xiyou_search(query: str, limit: int = 5) -> list[dict]:
    """Search the Xiyou manual knowledge base."""
    return search_knowledge(query=query, limit=limit)


@mcp.tool()
def xiyou_answer(query: str, limit: int = 5) -> dict:
    """Answer a question with RAG over the Xiyou manual knowledge base."""
    return answer_with_rag(query=query, limit=limit)


@mcp.tool()
def xiyou_guide(query: str) -> dict:
    """Match and return a structured campus procedure guide."""
    return guide_procedure(query=query)


@mcp.tool()
def xiyou_knowledge_stats() -> dict:
    """Return knowledge base document/corpus/chunk statistics."""
    return get_knowledge_stats()


@mcp.tool()
def xiyou_eval_summary() -> dict:
    """Return RAG evaluation summary."""
    return get_eval_summary()


if __name__ == "__main__":
    mcp.run()
