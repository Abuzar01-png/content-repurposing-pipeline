"""Source intake: URL or pasted text -> clean source.txt + metadata.

Uses only the standard library for HTML-to-text extraction so the pipeline has
no heavy scraping dependency and stays runnable offline.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib import request as urlrequest
from urllib.parse import urlparse

_SKIP_TAGS = {"script", "style", "noscript", "svg", "head", "title", "meta", "link", "iframe"}
# Void elements have no closing tag — they must not affect skip-depth tracking.
_VOID_TAGS = {"meta", "link", "img", "br", "hr", "input", "area", "base", "col",
              "embed", "source", "track", "wbr"}


class _TextExtractor(HTMLParser):
    """Collect visible text from an HTML document, aware of block boundaries."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_depth = 0
        self._block_tags = {
            "p", "div", "section", "article", "br", "li", "h1", "h2", "h3",
            "h4", "h5", "h6", "blockquote", "tr", "ul", "ol", "table", "header", "footer",
        }

    def handle_starttag(self, tag: str, attrs: list) -> None:
        t = tag.lower()
        if t in _SKIP_TAGS and t not in _VOID_TAGS:
            self._skip_depth += 1
        if self._skip_depth == 0 and t in self._block_tags:
            self.parts.append("\n")

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        # Self-closing form; treat like a non-skipped inline/void tag.
        t = tag.lower()
        if self._skip_depth == 0 and t in self._block_tags:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data.strip():
            self.parts.append(data)


def _html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    raw = "".join(parser.parts)
    # Collapse blank lines and strip leftover tags once more for safety.
    raw = re.sub(r"<[^>]+>", " ", raw)
    raw = re.sub(r"[ \t\r\f\v]+", " ", raw)
    lines = [ln.strip() for ln in raw.splitlines()]
    lines = [ln for ln in lines if ln]
    return "\n\n".join(lines).strip()


def _guess_title_from_text(text: str, limit: int = 15) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line and len(line) <= limit:
            return line
    words = text.split()
    return " ".join(words[:8]) if words else "Untitled source"


def fetch_url(url: str, timeout: int = 30) -> tuple[str, str]:
    """Fetch and extract clean text from a URL. Returns (title, clean_text)."""
    req = urlrequest.Request(url, headers={"User-Agent": "Mozilla/5.0 (content-repurposer)"})
    with urlrequest.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")

    # Prefer the <title> tag.
    title = ""
    tmatch = re.search(r"<title[^>]*>(.*?)</title>", raw, re.IGNORECASE | re.DOTALL)
    if tmatch:
        title = re.sub(r"\s+", " ", tmatch.group(1)).strip()

    text = _html_to_text(raw)
    if not title:
        title = _guess_title_from_text(text)
    return title, text


@dataclass
class Source:
    url: str = ""
    title: str = ""
    text: str = ""
    content_type: str = "text"  # 'url' or 'text'
    fetched_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def word_count(self) -> int:
        return len(self.text.split())


def ingest(raw_input: str) -> Source:
    """Turn a URL or pasted text into a clean Source object.

    Heuristic: if it looks like an http(s) URL, fetch it; otherwise treat the
    whole input as the pasted text content.
    """
    stripped = raw_input.strip()
    parsed = urlparse(stripped)
    is_url = parsed.scheme in ("http", "https") and bool(parsed.netloc)

    if is_url:
        title, text = fetch_url(stripped)
        return Source(url=stripped, title=title, text=text, content_type="url")
    return Source(title=_guess_title_from_text(stripped), text=stripped, content_type="text")


def save_source(source: Source, pack_dir: Path) -> Path:
    """Persist the cleaned source text into the pack folder."""
    source_path = pack_dir / "source.txt"
    header = f"TITLE: {source.title}\nURL: {source.url or '(pasted text)'}\nFETCHED_AT: {source.fetched_at}\n"
    header += f"CONTENT_TYPE: {source.content_type}\nWORDS: {source.word_count}\n" + "=" * 60 + "\n\n"
    source_path.write_text(header + source.text, encoding="utf-8")
    return source_path
