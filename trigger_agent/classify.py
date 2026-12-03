"""Turn raw items into typed signals using the keyword rules in signals.yaml."""
from __future__ import annotations

from datetime import date, timedelta

from .models import RawItem, Signal

# Which signal types each kind of item is allowed to produce.
KIND_TO_TYPES = {
    "job": ["hiring_crypto_derivatives", "hiring_crypto_trading",
            "hiring_execution_infra", "hiring_treasury_ops"],
    "filing": ["etf_market_maker", "new_fund_filing"],
    "news": ["regulatory_license", "funding_or_expansion_news"],
}


def classify(items: list[RawItem], cfg: dict) -> list[Signal]:
    types = cfg["signal_types"]
    cutoff = date.today() - timedelta(days=cfg.get("lookback_days", 60))
    signals: list[Signal] = []
    seen: set[tuple] = set()

    for item in items:
        if item.published < cutoff:
            continue
        haystack = f"{item.title} {item.text}".lower()
        # First matching type wins; order in KIND_TO_TYPES is most-specific first.
        for t in KIND_TO_TYPES.get(item.kind, []):
            if any(k.lower() in haystack for k in types[t]["keywords"]):
                key = (item.firm.lower(), t, item.title.lower())
                if key not in seen:
                    seen.add(key)
                    signals.append(Signal(
                        firm=item.firm, signal_type=t, title=item.title,
                        url=item.url, published=item.published, source=item.source,
                    ))
                break
    return signals
