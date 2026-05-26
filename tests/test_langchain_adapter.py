from langchain_core.documents import Document

from backend.app.rag.langchain_adapter import LangChainRagAdapter


def test_langchain_adapter_returns_documents() -> None:
    adapter = LangChainRagAdapter()

    documents = adapter.get_relevant_documents("VPN需要什么账号", limit=1)

    assert documents
    assert isinstance(documents[0], Document)
    assert documents[0].page_content
    assert "title" in documents[0].metadata


def test_langchain_adapter_invoke_shape() -> None:
    adapter = LangChainRagAdapter()

    result = adapter.invoke("校园网 VPN 怎么使用", limit=1)

    assert set(result) == {"answer", "documents", "citations", "used_llm"}
    assert isinstance(result["documents"], list)
