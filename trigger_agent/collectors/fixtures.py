"""Sample mode: replay a saved snapshot of real public data, no network needed.

fixtures/sample_real_items.json holds real job posts, SEC filings and news
collected on its `as_of` date, each with a link to its source. Scoring runs
as of that date so the sample report is reproducible.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from ..models import RawItem

SNAPSHOT = Path(__file__).resolve().parents[2] / "fixtures" / "sample_real_items.json"


def collect_fixtures(path: Path | None = None) -> tuple[list[RawItem], date]:
    data = json.loads((path or SNAPSHOT).read_text())
    items = [
        RawItem(
            firm=r["firm"], source=r["source"], kind=r["kind"], title=r["title"].strip(),
            url=r.get("url", ""), text=r.get("text", ""),
            published=date.fromisoformat(r["published"]),
        )
        for r in data["items"]
    ]
    return items, date.fromisoformat(data["as_of"])
