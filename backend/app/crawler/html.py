from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from backend.app.crawler.models import Attachment

ATTACHMENT_MARKERS = (
    ".pdf",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".md",
    ".markdown",
    ".zip",
    "download.jsp",
)


def extract_title(soup: BeautifulSoup) -> str:
    for selector in ("h5[align='center']", ".v_news_content h5", ".news-title", ".article-title"):
        node = soup.select_one(selector)
        if node and node.get_text(strip=True):
            return node.get_text(strip=True)

    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True) and h1.get_text(strip=True) not in {"重点关注", "通知公告"}:
        return h1.get_text(strip=True)

    title = soup.find("title")
    if title and title.get_text(strip=True):
        return title.get_text(strip=True).split("-")[0].strip()
    return "untitled"


def extract_content(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "iframe"]):
        tag.decompose()

    candidates = [
        soup.find("article"),
        soup.find(class_=re.compile("content|article|detail|main|v_news_content", re.I)),
        soup.find(id=re.compile("content|article|detail|main", re.I)),
        soup.body,
    ]
    node = next((item for item in candidates if item), soup)
    lines = [line.strip() for line in node.get_text("\n").splitlines()]
    lines = [line for line in lines if line and not _is_noise_line(line)]
    return "\n".join(lines)


def extract_attachments(base_url: str, html: str) -> list[Attachment]:
    soup = BeautifulSoup(html, "lxml")
    attachments: list[Attachment] = []
    seen: set[str] = set()
    for link in soup.find_all("a", href=True):
        href = link["href"].strip()
        lowered = href.lower()
        if not any(marker in lowered for marker in ATTACHMENT_MARKERS):
            continue
        absolute_url = urljoin(base_url, href)
        if absolute_url in seen:
            continue
        seen.add(absolute_url)
        name = link.get_text(" ", strip=True) or absolute_url.rsplit("/", 1)[-1]
        attachments.append(Attachment(name=name, url=absolute_url))
    return attachments


def discover_article_links(base_url: str, html: str, allowed_domains: set[str], limit: int = 10) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        text = anchor.get_text(" ", strip=True)
        absolute_url = urljoin(base_url, href)
        parsed = urlparse(absolute_url)
        if parsed.netloc not in allowed_domains:
            continue
        if absolute_url in seen:
            continue
        if not _looks_like_article_url(absolute_url, text):
            continue
        seen.add(absolute_url)
        links.append(absolute_url)
        if len(links) >= limit:
            break
    return links


def _is_noise_line(line: str) -> bool:
    noise_prefixes = ("版权所有", "地址：", "邮编：", "电话：")
    if line.startswith(noise_prefixes):
        return True
    noise_exact = {
        "点击数：",
        "上一篇：",
        "下一篇：",
        "关闭",
        "首页",
        "学校主页",
        "联系我们",
        "通知公告",
        "更多",
    }
    if line in noise_exact:
        return True
    if re.match(r"^(上一篇|下一篇)：", line):
        return True
    if re.match(r"^时间：\d{4}-\d{2}-\d{2}$", line):
        return False
    if len(line) <= 2 and not re.search(r"[\u4e00-\u9fff]", line):
        return True
    return False


def _looks_like_article_url(url: str, text: str) -> bool:
    lowered = url.lower()
    if not text or len(text.strip()) < 4:
        return False
    if any(part in lowered for part in ("/info/", "content.jsp", "news", "tzgg")):
        return True
    if re.search(r"/\d{4,}/\d+\.htm$", lowered):
        return True
    return False
