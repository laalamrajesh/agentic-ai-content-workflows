"""Host classification + pluggable adapter registry."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING
from urllib.parse import urlparse

if TYPE_CHECKING:
    from workflows.dsa_question_generation.scrapers.base import CompetitorAdapter

_HOST_TO_PLATFORM: dict[str, str] = {
    "leetcode.com": "leetcode",
    "codeforces.com": "codeforces",
    "hackerrank.com": "hackerrank",
    "geeksforgeeks.org": "geeksforgeeks",
}


def classify_url(url: str) -> str:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    return _HOST_TO_PLATFORM.get(host, "")


def is_doc_url(url: str | None) -> bool:
    if not url:
        return False
    lower = url.lower()
    return lower.endswith((".pdf", ".docx", ".doc", ".md", ".txt"))


def _load_leetcode() -> "CompetitorAdapter":
    from workflows.dsa_question_generation.scrapers.leetcode import LeetCodeAdapter
    return LeetCodeAdapter()


def _load_codeforces() -> "CompetitorAdapter":
    from workflows.dsa_question_generation.scrapers.codeforces import CodeforcesAdapter
    return CodeforcesAdapter()


def _load_hackerrank() -> "CompetitorAdapter":
    from workflows.dsa_question_generation.scrapers.hackerrank import HackerRankAdapter
    return HackerRankAdapter()


def _load_gfg() -> "CompetitorAdapter":
    from workflows.dsa_question_generation.scrapers.geeksforgeeks import GeeksforGeeksAdapter
    return GeeksforGeeksAdapter()


_ADAPTER_FACTORIES: dict[str, Callable[[], "CompetitorAdapter"]] = {
    "leetcode": _load_leetcode,
    "codeforces": _load_codeforces,
    "hackerrank": _load_hackerrank,
    "geeksforgeeks": _load_gfg,
}


class AdapterRegistry:
    @staticmethod
    def get(platform: str) -> "CompetitorAdapter":
        slug = (platform or "").strip().lower()
        if slug not in _ADAPTER_FACTORIES:
            raise KeyError(
                f"No competitor adapter registered for platform={platform!r}; "
                f"known: {sorted(_ADAPTER_FACTORIES)}"
            )
        return _ADAPTER_FACTORIES[slug]()

    @staticmethod
    def known_platforms() -> list[str]:
        return sorted(_ADAPTER_FACTORIES)
