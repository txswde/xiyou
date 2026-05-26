import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.rag.vector_store import ChunkVectorStore  # noqa: E402


def main() -> None:
    chunks_path = ROOT / "data" / "processed" / "chunks.jsonl"
    store = ChunkVectorStore()
    count = store.index_chunks(chunks_path)
    print(f"indexed chunks: {count}")
    print("note: vector store is configured by VECTOR_DB; default is Chroma.")


if __name__ == "__main__":
    main()
