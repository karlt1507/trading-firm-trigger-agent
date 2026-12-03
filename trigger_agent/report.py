"""Write the ranked results as a Markdown report and a CSV."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from .enrich import persona_for
from .models import FirmScore

LABELS = {
    "hiring_crypto_derivatives": "Hiring: crypto derivatives",
    "hiring_crypto_trading": "Hiring: crypto team",
    "hiring_execution_infra": "Hiring: execution infra",
    "hiring_treasury_ops": "Hiring: treasury/ops",
    "new_fund_filing": "New fund (Form D)",
    "etf_market_maker": "Crypto ETF market maker",
    "funding_or_expansion_news": "Funding / expansion",
    "regulatory_license": "New license",
}


def _bar(score: float) -> str:
    filled = round(score / 10)
    return "█" * filled + "░" * (10 - filled)


def write_markdown(scores: list[FirmScore], path: Path, top_n: int = 10, demo: bool = False,
                   run_date: date | None = None, no_signal: list[str] | None = None) -> None:
    lines = [f"# Trading firm trigger report — {(run_date or date.today()).isoformat()}", ""]
    if demo:
        lines += [
            "> **Sample run** on a snapshot of real public data collected on this date: "
            "job-board APIs (Greenhouse, Lever), SEC EDGAR and news. Every signal links "
            "to its source. Postings may have closed since.", "",
        ]
    lines += [
        "| Rank | Firm | Type | Score | Signals | Contact |",
        "|---:|---|---|---|---|---|",
    ]
    for i, fs in enumerate(scores[:top_n], 1):
        tag = "" if fs.firm.on_watchlist else " 🆕"
        lines.append(
            f"| {i} | {fs.firm.name}{tag} | {fs.firm.type.replace('_', ' ')} | "
            f"`{_bar(fs.score)}` {fs.score:.0f} | "
            f"{', '.join(LABELS[t] for t in fs.signal_types)} | {persona_for(fs)} |"
        )
    lines += ["", "🆕 = discovered from filings, not on the watchlist"]
    if no_signal:
        lines += ["", f"Checked with no signals in the window: {', '.join(no_signal)}"]
    lines.append("")

    for i, fs in enumerate(scores[:top_n], 1):
        lines += [f"## {i}. {fs.firm.name} — {fs.score:.0f}/100", ""]
        if fs.brief:
            refs = " ".join(f"[[{n}]]({s.url})" for n, s in enumerate(fs.signals, 1))
            lines += [f"**Why now:** {fs.brief} {refs}", ""]
        lines += [f"**Angle:** {fs.angles[0]}", "", "**Signals**", ""]
        for n, s in enumerate(fs.signals, 1):
            lines.append(
                f"{n}. {LABELS[s.signal_type]} · {s.title} · {s.published.isoformat()} · "
                f"+{s.points:.0f}  \n   Source: <{s.url}>"
            )
        if fs.opener:
            lines += ["", f"**Suggested opener** (to {persona_for(fs)}):", "", f"> {fs.opener}"]
        lines.append("")

    path.write_text("\n".join(lines))


def write_csv(scores: list[FirmScore], path: Path) -> None:
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "firm", "type", "score", "on_watchlist", "signal_types",
                    "top_signal", "top_signal_url", "all_source_urls", "contact_persona", "angle",
                    "why_now", "opener"])
        for i, fs in enumerate(scores, 1):
            top = fs.signals[0]
            w.writerow([i, fs.firm.name, fs.firm.type, fs.score, fs.firm.on_watchlist,
                        "; ".join(fs.signal_types), top.title, top.url,
                        " | ".join(s.url for s in fs.signals), persona_for(fs),
                        fs.angles[0], fs.brief, fs.opener])


def write_signals_csv(scores: list[FirmScore], path: Path) -> None:
    """One row per signal, each with the link to where it was found."""
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["firm", "firm_score", "signal_type", "title", "published", "points",
                    "source", "source_url"])
        for fs in scores:
            for s in fs.signals:
                w.writerow([fs.firm.name, fs.score, s.signal_type, s.title,
                            s.published.isoformat(), s.points, s.source, s.url])
