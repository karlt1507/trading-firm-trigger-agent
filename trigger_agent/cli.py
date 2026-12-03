"""Command line entry point.

    python -m trigger_agent --sample        # replay saved real snapshot, no network
    python -m trigger_agent                 # live: job boards + EDGAR + news
    python -m trigger_agent --sources jobs,edgar --top 15 --no-llm
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from . import collectors
from .classify import classify
from .config import ROOT, load_signal_config, load_watchlist
from .enrich import enrich
from .links import ensure_links
from .report import write_csv, write_markdown, write_signals_csv
from .scoring import score_firms

ALL_SOURCES = ["jobs", "edgar", "news"]


def main(argv: list[str] | None = None) -> None:
    load_dotenv(ROOT / ".env")
    p = argparse.ArgumentParser(description="Find trading firms with a fresh reason to add a venue.")
    p.add_argument("--demo", "--sample", dest="demo", action="store_true",
                   help="replay the saved snapshot of real public data, no network")
    p.add_argument("--sources", default=",".join(ALL_SOURCES), help="comma list: jobs,edgar,news")
    p.add_argument("--top", type=int, default=10, help="firms to brief and include in the report")
    p.add_argument("--no-llm", action="store_true", help="skip Claude, use rule-based briefs")
    p.add_argument("--out", default=str(ROOT / "output"), help="output folder")
    args = p.parse_args(argv)

    watchlist = load_watchlist()
    cfg = load_signal_config()
    lookback = cfg.get("lookback_days", 60)

    print(f"Watchlist: {len(watchlist)} firms")
    if args.demo:
        items, as_of = collectors.collect_fixtures()
        cfg["as_of"] = as_of
        print(f"Sample mode: {len(items)} real items from the snapshot taken {as_of}")
    else:
        sources = {s.strip() for s in args.sources.split(",")}
        items = []
        if "jobs" in sources:
            print("Collecting job boards...")
            items += collectors.collect_jobs(watchlist)
        if "edgar" in sources:
            print("Searching SEC EDGAR...")
            items += collectors.collect_new_funds(lookback)
            items += collectors.collect_etf_mentions(watchlist, lookback)
        if "news" in sources:
            print("Searching news...")
            items += collectors.collect_news(watchlist, lookback)
        print(f"Collected {len(items)} raw items")

    ats_by_firm = {n.lower(): f.ats for f in watchlist for n in f.names() if f.ats}
    ensure_links(items, ats_by_firm, demo=args.demo)
    signals = classify(items, cfg, watchlist)
    print(f"Classified {len(signals)} buying signals")

    scores = score_firms(signals, watchlist, cfg)
    enrich(scores, top_n=args.top, use_llm=not args.no_llm)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    run_date = cfg.get("as_of") or date.today()
    stem = f"{'sample' if args.demo else 'triggers'}-{run_date.isoformat()}"
    scored = {fs.firm.name for fs in scores}
    no_signal = [f.name for f in watchlist if f.name not in scored]
    write_markdown(scores, out / f"{stem}.md", top_n=args.top, demo=args.demo,
                   run_date=run_date, no_signal=no_signal)
    write_csv(scores, out / f"{stem}.csv")
    write_signals_csv(scores, out / f"{stem}-signals.csv")

    print("\nTop firms:")
    for i, fs in enumerate(scores[: min(args.top, 5)], 1):
        print(f"  {i}. {fs.firm.name:<28} {fs.score:>5.1f}  {', '.join(fs.signal_types)}")
        for s in fs.signals:
            print(f"       - {s.title}\n         {s.url}")
    print(f"\nReport:  {out / (stem + '.md')}")
    print(f"CSV:     {out / (stem + '.csv')}  (one row per firm)")
    print(f"Signals: {out / (stem + '-signals.csv')}  (one row per signal, with source link)")
