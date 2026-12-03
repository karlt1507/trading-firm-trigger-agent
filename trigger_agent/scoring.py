"""Score each firm's buying window from its signals.

score = sum(decayed signal weights, with diminishing returns per type)
        + stack bonus for each extra distinct signal type
        x firm-type fit, capped at 100.

The idea: one job post is noise; a derivatives hire + a new fund filing +
expansion news in the same month is a firm choosing venues right now.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date

from .models import Firm, FirmScore, Signal


def decayed(weight: float, published: date, half_life: float, as_of: date | None = None) -> float:
    age = max(((as_of or date.today()) - published).days, 0)
    return weight * 0.5 ** (age / half_life)


def score_firms(signals: list[Signal], watchlist: list[Firm], cfg: dict) -> list[FirmScore]:
    types = cfg["signal_types"]
    fit = cfg.get("firm_type_fit", {})
    half_life = cfg.get("recency_half_life_days", 14)
    stack_bonus = cfg.get("stack_bonus_per_type", 8)
    as_of = cfg.get("as_of")

    by_name = {n.lower(): f for f in watchlist for n in f.names()}
    grouped: dict[str, list[Signal]] = defaultdict(list)
    for s in signals:
        grouped[s.firm.lower()].append(s)

    results: list[FirmScore] = []
    for key, sigs in grouped.items():
        firm = by_name.get(key) or Firm(name=sigs[0].firm, on_watchlist=False)
        for s in sigs:
            s.points = round(decayed(types[s.signal_type]["weight"], s.published, half_life, as_of), 1)

        # Within a type, each extra signal counts half as much as the one before.
        total = 0.0
        per_type: dict[str, list[float]] = defaultdict(list)
        for s in sigs:
            per_type[s.signal_type].append(s.points)
        for pts in per_type.values():
            for i, p in enumerate(sorted(pts, reverse=True)):
                total += p * 0.5 ** i
        total += stack_bonus * (len(per_type) - 1)
        total *= fit.get(firm.type, fit.get("unknown", 0.85))

        sigs.sort(key=lambda s: s.points, reverse=True)
        ordered_types = sorted(per_type, key=lambda t: -max(per_type[t]))
        results.append(FirmScore(
            firm=firm,
            score=round(min(total, 100), 1),
            signals=sigs,
            angles=[types[t]["angle"] for t in ordered_types],
        ))

    return sorted(results, key=lambda r: r.score, reverse=True)
