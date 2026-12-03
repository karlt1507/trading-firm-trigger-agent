"""Write the "why now" brief, who to contact and a first-touch opener.

Uses Claude when ANTHROPIC_API_KEY is set; otherwise a rule-based fallback,
so the repo runs for anyone who clones it.
"""
from __future__ import annotations

import os

from .models import FirmScore

# Who usually owns the decision each signal points to.
PERSONA = {
    "hiring_crypto_derivatives": "Head of Trading / Head of Derivatives",
    "hiring_crypto_trading": "Head of Trading / Head of Digital Assets",
    "hiring_execution_infra": "CTO / Head of Trading Technology",
    "hiring_treasury_ops": "Head of Treasury / COO",
    "new_fund_filing": "Founder / CIO / COO",
    "etf_market_maker": "Head of ETF Trading / Head of Digital Assets",
    "funding_or_expansion_news": "CEO / Head of Business Development",
    "regulatory_license": "COO / Head of Business Development",
}

SYSTEM_PROMPT = """You are a senior institutional sales lead at ExampleX, a fictional
regulated crypto exchange offering spot, perpetuals, futures, cross-margin,
FIX/WebSocket APIs, co-location and off-exchange settlement.

Given public signals about a trading firm, write:
1. BRIEF: 2-3 sentences on why this firm is likely choosing venues or
   counterparties right now, citing the specific signals. No hype.
2. OPENER: a 3-4 sentence first-touch email to the persona named, referencing
   one signal naturally, offering one concrete, relevant thing, and ending with
   a low-friction ask. Sound like a peer who knows market structure, not a vendor.

Only use facts from the signals given; do not invent details.

Return exactly:
BRIEF: ...
OPENER: ..."""


def _signal_lines(fs: FirmScore) -> str:
    return "\n".join(
        f"- [{s.signal_type}] {s.title} ({s.published.isoformat()}, {s.source}: {s.url})"
        for s in fs.signals
    )


def persona_for(fs: FirmScore) -> str:
    return PERSONA.get(fs.signals[0].signal_type, "Head of Trading") if fs.signals else "Head of Trading"


PHRASES = {
    "hiring_crypto_derivatives": "hiring for crypto derivatives",
    "hiring_crypto_trading": "hiring for its crypto team",
    "hiring_execution_infra": "building out execution infrastructure",
    "hiring_treasury_ops": "staffing up crypto treasury and ops",
    "new_fund_filing": "raising a new digital asset fund",
    "etf_market_maker": "named as a market maker on a crypto ETF",
    "funding_or_expansion_news": "in the news for funding or expansion",
    "regulatory_license": "newly registered or licensed",
}

# Rule-based openers keyed by the strongest signal. {title} = that signal's title.
OPENERS = {
    "hiring_crypto_derivatives": (
        "Saw the {title} opening — looks like the derivatives book is growing. "
        "Desks at that stage usually hit the same two questions early: where the perps "
        "depth is, and whether margin nets across spot and futures. Happy to walk through "
        "how ExampleX handles cross-margin and API limits for firms like yours. Worth 15 minutes next week?"
    ),
    "hiring_crypto_trading": (
        "Noticed the {title} opening. When a firm grows its crypto team, venue choice "
        "and fee tier usually get locked in early. I can share what depth and maker "
        "economics look like on ExampleX for your style of flow. Open to a quick call?"
    ),
    "hiring_execution_infra": (
        "Saw the {title} role — sounds like you're investing in execution. If venue "
        "connectivity is on that roadmap, I can get your engineers FIX specs, rate-limit "
        "details and co-location options in one pass. Want me to send them over?"
    ),
    "hiring_treasury_ops": (
        "Noticed the {title} opening. Collateral sitting on exchanges is usually the first "
        "thing a growing crypto ops team tries to fix. Happy to show how off-exchange "
        "settlement works on ExampleX. Worth 15 minutes?"
    ),
    "new_fund_filing": (
        "Congrats on the new fund ({title}). Venue, custody and financing are much easier "
        "to set up before launch than after. Happy to map out onboarding so you're trading "
        "on day one. Would a short call this month help?"
    ),
    "etf_market_maker": (
        "Saw your firm {title}. Hedging creations and redemptions puts a premium on deep "
        "spot liquidity and clean settlement. Glad to share how other ETF liquidity "
        "providers use ExampleX for that. Open to comparing notes?"
    ),
    "funding_or_expansion_news": (
        "Congrats on the news (\"{title}\"). Expansion is usually when desks revisit their venue "
        "and counterparty lineup. Happy to show where ExampleX could fit as you scale. "
        "Worth a conversation?"
    ),
    "regulatory_license": (
        "Saw the headline: \"{title}.\" Congrats. New permissions usually mean new products "
        "and new hedging needs. Happy to walk through regulated derivatives access on "
        "ExampleX. Open to a quick call?"
    ),
}


def _fallback(fs: FirmScore) -> tuple[str, str]:
    top = fs.signals[0]
    kinds = [PHRASES[t] for t in fs.signal_types]
    if len(kinds) >= 3:
        read = "Three or more independent signals in one window: venue and counterparty decisions are likely being made now."
    elif len(kinds) == 2:
        read = "Two independent signals line up: a strong window to get in before venues are chosen."
    else:
        read = "One signal so far: worth a light first touch, and keep watching for a second."
    listed = kinds[0] if len(kinds) == 1 else ", ".join(kinds[:-1]) + " and " + kinds[-1]
    brief = f"{fs.firm.name} is {listed}. {read}"
    title = top.title.split(": ", 1)[-1] if top.signal_type == "new_fund_filing" else top.title
    title = title.split(" | ", 1)[-1]  # "Finance | Senior Analyst" -> "Senior Analyst"
    if top.signal_type == "etf_market_maker":
        title = title[0].lower() + title[1:]
    opener = OPENERS.get(top.signal_type, OPENERS["funding_or_expansion_news"]).format(title=title)
    return brief, opener


def _claude(fs: FirmScore) -> tuple[str, str]:
    import anthropic

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
        max_tokens=600,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": (
                f"Firm: {fs.firm.name}\nType: {fs.firm.type}\n"
                f"Persona: {persona_for(fs)}\nTrigger score: {fs.score}/100\n"
                f"Signals:\n{_signal_lines(fs)}\n\nSuggested angles:\n- "
                + "\n- ".join(fs.angles)
            ),
        }],
    )
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    brief, _, opener = text.partition("OPENER:")
    return brief.replace("BRIEF:", "").strip(), opener.strip()


def enrich(scores: list[FirmScore], top_n: int = 10, use_llm: bool = True) -> None:
    llm = use_llm and bool(os.getenv("ANTHROPIC_API_KEY"))
    for fs in scores[:top_n]:
        try:
            fs.brief, fs.opener = _claude(fs) if llm else _fallback(fs)
        except Exception as exc:
            print(f"  ! enrich: {fs.firm.name}: {exc} (using fallback)")
            fs.brief, fs.opener = _fallback(fs)
