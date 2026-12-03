"""Collect recent headlines about watchlist firms from Google News RSS."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import requests

from ..models import Firm, RawItem

TIMEOUT = 20
QUERY_SUFFIX = "(crypto OR \"digital asset\" OR bitcoin OR derivatives)"


def collect_news(firms: list[Firm], lookback_days: int) -> list[RawItem]:
    items: list[RawItem] = []
    for firm in firms:
        q = quote_plus(f'"{firm.name}" {QUERY_SUFFIX} when:{lookback_days}d')
        url = f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
        try:
            root = ET.fromstring(requests.get(url, timeout=TIMEOUT).content)
        except Exception as exc:
            print(f"  ! news: {firm.name}: {exc}")
            continue
        for node in root.iter("item"):
            title = node.findtext("title", "")
            pub = node.findtext("pubDate")
            try:
                published = parsedate_to_datetime(pub).date() if pub else date.today()
            except (TypeError, ValueError):
                published = date.today()
            items.append(RawItem(
                firm=firm.name, source="news", kind="news",
                title=title, url=node.findtext("link", ""), published=published,
                text=node.findtext("description", "") or "",
            ))
    return items
