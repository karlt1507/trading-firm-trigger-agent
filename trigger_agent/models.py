"""Core data types shared across the pipeline."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date


@dataclass
class Firm:
    name: str
    type: str = "unknown"
    aliases: list[str] = field(default_factory=list)
    ats: dict | None = None
    on_watchlist: bool = True

    def names(self) -> list[str]:
        return [self.name, *self.aliases]


@dataclass
class RawItem:
    """Something a collector found, before classification."""
    firm: str            # firm name as matched (watchlist name or discovered filer)
    source: str          # greenhouse | lever | ashby | edgar | news | fixture
    kind: str            # job | filing | news
    title: str
    url: str
    published: date
    text: str = ""       # extra text to match keywords against (location, team, snippet)


@dataclass
class Signal:
    firm: str
    signal_type: str
    title: str
    url: str
    published: date
    source: str
    points: float = 0.0  # weight after recency decay

    def to_dict(self) -> dict:
        d = asdict(self)
        d["published"] = self.published.isoformat()
        return d


@dataclass
class FirmScore:
    firm: Firm
    score: float
    signals: list[Signal]
    angles: list[str]
    brief: str = ""
    opener: str = ""

    @property
    def signal_types(self) -> list[str]:
        return sorted({s.signal_type for s in self.signals})
