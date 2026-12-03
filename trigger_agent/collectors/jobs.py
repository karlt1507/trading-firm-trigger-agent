"""Collect open roles from public applicant-tracking-system job boards.

Greenhouse, Lever and Ashby all expose public, unauthenticated JSON for a
company's job board. A trading firm posting crypto, derivatives or
execution roles is one of the clearest signs it is about to add venues.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

import requests

from ..models import Firm, RawItem

TIMEOUT = 20


def _iso_to_date(value: str | None) -> date:
    if not value:
        return date.today()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        return date.today()


def _greenhouse(firm: Firm, token: str) -> list[RawItem]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
    jobs = requests.get(url, timeout=TIMEOUT).json().get("jobs", [])
    return [
        RawItem(
            firm=firm.name, source="greenhouse", kind="job",
            title=j.get("title", ""),
            url=j.get("absolute_url", ""),
            published=_iso_to_date(j.get("updated_at")),
            text=(j.get("location") or {}).get("name", ""),
        )
        for j in jobs
    ]


def _lever(firm: Firm, token: str) -> list[RawItem]:
    url = f"https://api.lever.co/v0/postings/{token}?mode=json"
    jobs = requests.get(url, timeout=TIMEOUT).json()
    items = []
    for j in jobs if isinstance(jobs, list) else []:
        created = j.get("createdAt")
        published = (
            datetime.fromtimestamp(created / 1000, tz=timezone.utc).date()
            if created else date.today()
        )
        cats = j.get("categories") or {}
        items.append(RawItem(
            firm=firm.name, source="lever", kind="job",
            title=j.get("text", ""),
            url=j.get("hostedUrl", ""),
            published=published,
            text=" ".join(str(v) for v in cats.values()),
        ))
    return items


def _ashby(firm: Firm, token: str) -> list[RawItem]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"
    jobs = requests.get(url, timeout=TIMEOUT).json().get("jobs", [])
    return [
        RawItem(
            firm=firm.name, source="ashby", kind="job",
            title=j.get("title", ""),
            url=j.get("jobUrl", ""),
            published=_iso_to_date(j.get("publishedAt")),
            text=f"{j.get('department', '')} {j.get('location', '')}",
        )
        for j in jobs
    ]


PROVIDERS = {"greenhouse": _greenhouse, "lever": _lever, "ashby": _ashby}


def collect_jobs(firms: list[Firm]) -> list[RawItem]:
    items: list[RawItem] = []
    for firm in firms:
        if not firm.ats:
            continue
        fetch = PROVIDERS.get(firm.ats.get("provider", ""))
        if not fetch:
            continue
        try:
            items.extend(fetch(firm, firm.ats["token"]))
        except Exception as exc:  # one bad board shouldn't stop the run
            print(f"  ! jobs: {firm.name} ({firm.ats.get('provider')}): {exc}")
    return items
