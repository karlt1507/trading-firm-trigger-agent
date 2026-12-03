"""Load watchlist and signal config."""
from __future__ import annotations

from pathlib import Path

import yaml

from .models import Firm

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"


def load_watchlist(path: Path | None = None) -> list[Firm]:
    data = yaml.safe_load((path or CONFIG_DIR / "watchlist.yaml").read_text())
    return [
        Firm(
            name=f["name"],
            type=f.get("type", "unknown"),
            aliases=f.get("aliases", []),
            ats=f.get("ats"),
        )
        for f in data.get("firms", [])
    ]


def load_signal_config(path: Path | None = None) -> dict:
    return yaml.safe_load((path or CONFIG_DIR / "signals.yaml").read_text())
