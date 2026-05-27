from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from backend.app.core.config import settings
from backend.app.crawler.html import (
    discover_article_links,
    extract_attachments,
    extract_content,
    extract_title,
)
from backend.app.crawler.models import CrawledDocument
from backend.app.crawler.seeds import ALLOWED_DOMAINS, MAX_DISCOVERED_ARTICLES_PER_SEED
from backend.app.document.cleaner import clean_text
from backend.app.document.extractors import extract_file_text
from backend.app.document.multimodal import extract_pdf_images_with_descriptions


class XuptCrawler:
    def __init__(self, raw_html_dir: Path, raw_files_dir: Path, processed_dir: Path) -> None:
        self.raw_html_dir = raw_html_dir
        self.raw_files_dir = raw_files_dir
        self.processed_dir = processed_dir
        self.raw_html_dir.mkdir(parents=True, exist_ok=True)
        self.raw_files_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.client = httpx.Client(
            follow_redirects=True,
            timeout=settings.crawler_timeout_seconds,
            verify=False,
            headers={
                "User-Agent": "XiyouManualBot/0.1 student RAG project",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
        )

    def crawl_urls(self, urls: list[str]) -> list[CrawledDocument]:
        documents = []
        article_urls = self.discover_urls(urls)
        for url in article_urls:
            try:
                document = self.crawl_article(url)
                if _is_useful_document(document):
                    documents.append(document)
                else:
                    print(f"[skip] low quality or irrelevant document: {url} {document.title}")
            except Exception as exc:
                print(f"[warn] failed to crawl article: {url} {exc}")
            time.sleep(settings.crawler_delay_seconds)
        self.write_jsonl(documents)
        return documents

    def discover_urls(self, urls: list[str]) -> list[str]:
        discovered: list[str] = []
        seen: set[str] = set()
        for url in urls:
            if url not in seen and _looks_like_direct_article(url):
                seen.add(url)
                discovered.append(url)
                continue
            try:
                response = self._get(url)
                response.raise_for_status()
                html = _decode_response(response)
            except Exception as exc:
                print(f"[warn] failed to discover from seed: {url} {exc}")
                continue
            links = discover_article_links(
                base_url=str(response.url),
                html=html,
                allowed_domains=ALLOWED_DOMAINS,
                limit=MAX_DISCOVERED_ARTICLES_PER_SEED,
            )
            for link in links:
                if link in seen:
                    continue
                seen.add(link)
                discovered.append(link)
        return discovered

    def crawl_article(self, url: str) -> CrawledDocument:
        response = self._get(url)
        response.raise_for_status()
        html = _decode_response(response)
        source_site = urlparse(str(response.url)).netloc

        soup = BeautifulSoup(html, "lxml")
        title = extract_title(soup)
        content = clean_text(extract_content(html))
        attachments = extract_attachments(str(response.url), html)

        page_id = _stable_id(str(response.url))
        html_path = self.raw_html_dir / f"{page_id}.html"
        html_path.write_text(html, encoding="utf-8")

        for attachment in attachments:
            try:
                local_path = self.download_attachment(attachment.url, page_id)
                attachment.local_path = str(local_path)
                attachment.doc_type = local_path.suffix.lower().lstrip(".") or "file"
                attachment.content = clean_text(extract_file_text(local_path))
                if local_path.suffix.lower() == ".pdf":
                    image_refs = extract_pdf_images_with_descriptions(
                        local_path,
                        self.raw_files_dir / "images" / local_path.stem,
                    )
                    attachment.image_refs = image_refs
                    image_text = "\n".join(
                        f"[image page={item['page']} index={item['image_index']}] {item['description']}"
                        for item in image_refs
                        if item.get("description")
                    )
                    if image_text:
                        attachment.content = clean_text(f"{attachment.content}\n\n{image_text}")
            except Exception as exc:
                attachment.content = ""
                attachment.doc_type = "download_failed"
                attachment.local_path = None
                print(f"[warn] failed to download attachment: {attachment.url} {exc}")

        return CrawledDocument(
            id=page_id,
            title=title,
            source_url=url,
            source_site=source_site,
            doc_type="html",
            content=content,
            attachments=attachments,
            metadata={
                "raw_html_path": str(html_path),
                "crawled_at": datetime.now(timezone.utc).isoformat(),
                "content_hash": _stable_id(_document_hash_text(title, content, attachments)),
                "ttl_days": str(_ttl_days_for(title, str(response.url))),
            },
        )

    def download_attachment(self, url: str, owner_id: str) -> Path:
        response = self._get(url)
        response.raise_for_status()
        suffix = _guess_suffix(url, response)
        filename = f"{owner_id}_{_stable_id(url)[:12]}{suffix}"
        path = self.raw_files_dir / filename
        path.write_bytes(response.content)
        time.sleep(settings.crawler_delay_seconds)
        return path

    def _get(self, url: str) -> httpx.Response:
        try:
            return self.client.get(url)
        except httpx.TransportError:
            if url.startswith("https://"):
                return self.client.get("http://" + url.removeprefix("https://"))
            raise

    def write_jsonl(self, documents: list[CrawledDocument]) -> Path:
        path = self.processed_dir / "documents.jsonl"
        with path.open("w", encoding="utf-8") as file:
            for document in documents:
                file.write(json.dumps(asdict(document), ensure_ascii=False) + "\n")
        return path


def _decode_response(response: httpx.Response) -> str:
    response.encoding = response.encoding or "utf-8"
    return response.text


def _stable_id(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _guess_suffix(url: str, response: httpx.Response) -> str:
    path = urlparse(url).path.lower()
    for suffix in (".pdf", ".docx", ".doc", ".xlsx", ".xls", ".md", ".markdown", ".zip"):
        if path.endswith(suffix):
            return suffix
    content_type = response.headers.get("content-type", "").lower()
    if "pdf" in content_type:
        return ".pdf"
    if "spreadsheet" in content_type or "excel" in content_type:
        return ".xlsx"
    if "word" in content_type:
        return ".docx"
    if "markdown" in content_type or "text/plain" in content_type:
        return ".md"
    return ".bin"


def _looks_like_direct_article(url: str) -> bool:
    lowered = url.lower()
    return "/info/" in lowered or lowered.endswith(".htm") or "/zn1/" in lowered or "/zy1/" in lowered


def _is_useful_document(document: CrawledDocument) -> bool:
    if document.title == "untitled":
        return False
    if document.title in {"通知公告", "招生信息", "新闻动态", "重点关注"}:
        return False
    if document.source_url and ("libweb.xupt.edu.cn/zn1/" in document.source_url or "libweb.xupt.edu.cn/zy1/" in document.source_url):
        return len(document.content) >= 20
    if len(document.content) > 120_000:
        return False
    if len(document.content) < 60 and not document.attachments:
        return False

    text = f"{document.title}\n{document.content}"
    if re.search(r"20(0\d|1[0-9])", document.title) and not re.search(r"202[4-6]", document.title):
        return False

    irrelevant_terms = ("招聘", "录取分数", "招生计划4045人", "招标公告", "中标", "采购")
    if any(term in document.title for term in irrelevant_terms):
        return False

    relevant_terms = (
        "新生",
        "入学",
        "报到",
        "缴费",
        "学费",
        "宿舍",
        "校园卡",
        "校园网",
        "网络",
        "无线",
        "邮箱",
        "企业微信",
        "一网通办",
        "VPN",
        "统一身份认证",
        "数字身份",
        "校园网络",
        "研究生",
        "继续教育",
        "图书馆",
        "借阅",
        "读者",
        "入馆",
        "馆际互借",
        "文献传递",
        "数据库",
        "电子资源",
        "校外访问",
        "校历",
        "选课",
        "考试",
        "成绩",
        "转专业",
        "休学",
        "复学",
        "毕业",
        "学籍",
        "资助",
        "绿色通道",
        "奖助",
        "奖学金",
        "助学金",
        "评优",
        "违纪",
        "处分",
        "网络行为",
        "心理咨询",
        "心理健康",
        "三助",
        "培养方案",
        "招生简章",
        "安全教育",
        "迎新",
        "资源聚合平台",
    )
    return any(term in text for term in relevant_terms)


def _document_hash_text(title: str, content: str, attachments: list) -> str:
    attachment_text = "\n".join(
        f"{item.name}\n{item.url}\n{item.content or ''}\n{json.dumps(item.image_refs, ensure_ascii=False)}"
        for item in attachments
    )
    return f"{title}\n{content}\n{attachment_text}"


def _ttl_days_for(title: str, url: str) -> int:
    text = f"{title}\n{url}"
    if any(term in text for term in ("通知", "公告", "报到", "新生", "活动", "迎新")):
        return 3
    if any(term in text for term in ("VPN", "校园网", "网络", "邮箱", "资源平台", "统一身份认证", "数字身份")):
        return 7
    if any(term in text for term in ("学籍", "管理办法", "学制", "借阅规则", "入馆须知")):
        return 30
    return settings.default_source_ttl_days
