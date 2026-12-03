"""Make sure every signal carries a web link to where it was found.

Live collectors return a direct link (the job posting, the SEC filing
folder, the news article). When an item arrives without one (a source
that omits it, or demo data), we build a link to the public search page
that surfaces it, so a rep can always click through and verify.
"""
from __future__ import annotations

from urllib.parse import quote, quote_plus

from .models import RawItem

BOARD_URLS = {
    "greenhouse": "https://boards.greenhouse.io/{token}",
    "lever": "https://jobs.lever.co/{token}",
    "ashby": "https://jobs.ashbyhq.com/{token}",
}


def _google_news(phrase: str) -> str:
    return f"https://news.google.com/search?q={quote_plus(chr(34) + phrase + chr(34))}"


def _web_search(query: str) -> str:
    return f"https://www.google.com/search?q={quote_plus(query)}"


def fallback_link(item: RawItem, ats: dict | None = None, demo: bool = False) -> str:
    """Best public link for an item that has no direct URL."""
    if item.kind == "job":
        if ats and not demo and ats.get("provider") in BOARD_URLS:
            return BOARD_URLS[ats["provider"]].format(token=ats["token"])
        return _web_search(f'"{item.firm}" "{item.title}" job')
    if item.kind == "filing":
        name = item.title.split(": ", 1)[-1] if item.title.startswith("Form D") else item.firm
        forms = "D" if item.title.startswith("Form D") else "497,S-1"
        return f'https://www.sec.gov/edgar/search/#/q=%22{quote(name)}%22&forms={forms}'
    if item.kind == "news":
        return _google_news(item.title)
    return _web_search(f'"{item.firm}" {item.title}')


def ensure_links(items: list[RawItem], ats_by_firm: dict[str, dict], demo: bool = False) -> None:
    for item in items:
        if not item.url:
            item.url = fallback_link(item, ats_by_firm.get(item.firm.lower()), demo)
