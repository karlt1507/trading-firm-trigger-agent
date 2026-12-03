"""Turn raw items into typed signals using the keyword rules in signals.yaml."""
from __future__ import annotations

import re
from datetime import date, timedelta

from .models import Firm, RawItem, Signal

# Which signal types each kind of item can produce, most specific first.
KIND_TO_TYPES = {
    "job": ["hiring_crypto_derivatives", "hiring_execution_infra",
            "hiring_treasury_ops", "hiring_crypto_trading"],
    "filing": ["etf_market_maker", "new_fund_filing"],
    "news": ["regulatory_license", "funding_or_expansion_news"],
}

# Firm types whose every role is crypto, even when the title doesn't say so.
CRYPTO_NATIVE = {"crypto_native_mm"}

# Fund vehicles filed as separate entities ("... Onshore LP", "... Offshore Ltd")
# are one buying decision, so group them under one name.
_VEHICLE = re.compile(r",?\s+(onshore|offshore|master|feeder|us|cayman)?\s*"
                      r"(lp|l\.p\.|ltd|llc|inc|fund ltd|corp\.?)\s*$", re.I)


def canonical_name(name: str) -> str:
    base = _VEHICLE.sub("", name.strip())
    base = re.sub(r"\s+(onshore|offshore)$", "", base, flags=re.I)
    return base.strip()


def classify(items: list[RawItem], cfg: dict, watchlist: list[Firm] | None = None) -> list[Signal]:
    types = cfg["signal_types"]
    as_of: date = cfg.get("as_of") or date.today()
    cutoff = as_of - timedelta(days=cfg.get("lookback_days", 120))
    firm_type = {n.lower(): f.type for f in (watchlist or []) for n in f.names()}
    signals: list[Signal] = []
    seen: set[tuple] = set()

    for item in items:
        if item.published < cutoff or item.published > as_of:
            continue
        haystack = f"{item.title} {item.text}".lower()
        if item.kind == "job" and firm_type.get(item.firm.lower()) in CRYPTO_NATIVE:
            haystack += " crypto"
        for t in KIND_TO_TYPES.get(item.kind, []):
            rule = types[t]
            if rule.get("requires_crypto") and not any(
                k in haystack for k in cfg.get("crypto_terms", [])
            ):
                continue
            if any(k.lower() in haystack for k in rule["keywords"]):
                firm = item.firm if item.kind != "filing" else canonical_name(item.firm)
                key = (firm.lower(), t, item.title.lower())
                if key not in seen:
                    seen.add(key)
                    signals.append(Signal(
                        firm=firm, signal_type=t, title=item.title,
                        url=item.url, published=item.published, source=item.source,
                    ))
                break
    return signals
