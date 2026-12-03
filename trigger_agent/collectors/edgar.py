"""Collect SEC EDGAR filings via the public full-text search.

Two uses:
  * new_fund_filing  - Form D filings mentioning digital assets. A new private
    fund raise usually means a firm is about to pick venues, custody and
    financing. Filers not on the watchlist are surfaced as *discovered* firms.
  * etf_market_maker - prospectuses (Form 497 / S-1) naming watchlist firms
    as authorized participants or market makers on crypto ETFs.

SEC asks automated clients to send a User-Agent with a contact email
(set SEC_USER_AGENT in .env) and to stay under 10 requests per second.
"""
from __future__ import annotations

import os
import time
from datetime import date, timedelta

import requests

from ..models import Firm, RawItem

SEARCH_URL = "https://efts.sec.gov/LATEST/search-index"
TIMEOUT = 20


def _headers() -> dict:
    ua = os.getenv("SEC_USER_AGENT", "trading-firm-trigger-agent contact@example.com")
    return {"User-Agent": ua, "Accept": "application/json"}


def _search(query: str, forms: str, since: date) -> list[dict]:
    params = {
        "q": query,
        "forms": forms,
        "dateRange": "custom",
        "startdt": since.isoformat(),
        "enddt": date.today().isoformat(),
    }
    resp = requests.get(SEARCH_URL, params=params, headers=_headers(), timeout=TIMEOUT)
    resp.raise_for_status()
    time.sleep(0.2)  # be polite to EDGAR
    return resp.json().get("hits", {}).get("hits", [])


def _filing_url(src: dict, hit_id: str) -> str:
    ciks = src.get("ciks") or []
    adsh = (src.get("adsh") or hit_id.split(":")[0]).replace("-", "")
    if ciks:
        return f"https://www.sec.gov/Archives/edgar/data/{int(ciks[0])}/{adsh}/"
    return "https://www.sec.gov/edgar/search/#/q=" + "%22" + str(src.get("adsh", "")) + "%22"


def _clean_name(display_name: str) -> str:
    # "Example Fund LP  (CIK 0001234567)" -> "Example Fund LP"
    return display_name.split("(CIK")[0].strip()


def collect_new_funds(lookback_days: int) -> list[RawItem]:
    since = date.today() - timedelta(days=lookback_days)
    items = []
    try:
        hits = _search('"digital asset" OR "crypto"', "D", since)
    except Exception as exc:
        print(f"  ! edgar Form D search: {exc}")
        return items
    for h in hits:
        src = h.get("_source", {})
        if src.get("form", "D") != "D":  # skip D/A amendments: only new raises are triggers
            continue
        names = src.get("display_names") or ["Unknown filer"]
        items.append(RawItem(
            firm=_clean_name(names[0]), source="edgar", kind="filing",
            title=f"Form D filed: {_clean_name(names[0])}",
            url=_filing_url(src, h.get("_id", "")),
            published=date.fromisoformat(src.get("file_date", date.today().isoformat())),
            text="digital asset crypto new fund",
        ))
    return items


def collect_etf_mentions(firms: list[Firm], lookback_days: int) -> list[RawItem]:
    since = date.today() - timedelta(days=lookback_days)
    items = []
    for firm in firms:
        query = f'"{firm.name}" AND ("authorized participant" OR "market maker") AND (bitcoin OR ether OR crypto)'
        try:
            hits = _search(query, "497,S-1,S-1/A", since)
        except Exception as exc:
            print(f"  ! edgar ETF search: {firm.name}: {exc}")
            continue
        for h in hits[:3]:
            src = h.get("_source", {})
            issuer = _clean_name((src.get("display_names") or ["crypto ETF"])[0])
            items.append(RawItem(
                firm=firm.name, source="edgar", kind="filing",
                title=f"Named in {src.get('form', 'prospectus')} for {issuer}",
                url=_filing_url(src, h.get("_id", "")),
                published=date.fromisoformat(src.get("file_date", date.today().isoformat())),
                text="authorized participant market maker crypto ETF",
            ))
    return items
