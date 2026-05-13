"""URL scraping utilities for dsa_question_generation."""
from __future__ import annotations
from typing import Any

async def fetch_url_text(url: str, *, timeout: float = 20.0) -> str:
    """Fetch URL and return text content."""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(url, follow_redirects=True,
                                   headers={"User-Agent": "Mozilla/5.0"})
            return resp.text
    except Exception as exc:
        return f"[fetch_error: {exc}]"

def extract_title_from_html(html: str) -> str:
    """Extract page title from HTML."""
    import re
    m = re.search(r"<title[^>]*>([^<]+)</title>", html, re.I)
    return m.group(1).strip() if m else ""

def strip_html_tags(html: str) -> str:
    """Strip HTML tags from content."""
    import re
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
