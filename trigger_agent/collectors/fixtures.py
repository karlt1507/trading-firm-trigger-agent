"""Demo mode: load synthetic items so the pipeline runs with no network.

Dates are stored as `days_ago` so the demo always looks current.
All firms and events in the fixture file are fictional.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from ..models import RawItem

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "demo_items.json"


def collect_fixtures(path: Path | None = None) -> list[RawItem]:
    rows = json.loads((path or FIXTURE).read_text())
    today = date.today()
    return [
        RawItem(
            firm=r["firm"], source=r["source"], kind=r["kind"], title=r["title"],
            url=r.get("url", ""), text=r.get("text", ""),
            published=today - timedelta(days=r["days_ago"]),
        )
        for r in rows
    ]
