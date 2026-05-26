from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.crawler.client import XuptCrawler  # noqa: E402
from backend.app.crawler.seeds import XUPT_SEED_URLS  # noqa: E402


def main() -> None:
    crawler = XuptCrawler(
        raw_html_dir=ROOT / "data" / "raw" / "html",
        raw_files_dir=ROOT / "data" / "raw" / "files",
        processed_dir=ROOT / "data" / "processed",
    )
    documents = crawler.crawl_urls(XUPT_SEED_URLS)
    print(f"crawled {len(documents)} pages")
    print(ROOT / "data" / "processed" / "documents.jsonl")


if __name__ == "__main__":
    main()
