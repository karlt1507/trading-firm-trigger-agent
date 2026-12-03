# Trading Firm Trigger Agent

**Find trading firms with a fresh reason to add a crypto venue before they've picked one.**

Most institutional outreach to trading firms is badly timed. A desk that's happy with its venues won't take the meeting. A desk that's mid-expansion picks its venues in a few weeks and then stops listening. This agent watches public signals that a firm has just entered that window. It scores how urgent each firm is and writes the "why now", who to contact and a first-touch opener for each one.

Built by an institutional sales leader to show the prospecting workflow I'd want my team running every morning.

---

## What it catches

| Signal | Where it comes from | Why it matters |
|---|---|---|
| Hiring crypto derivatives traders | Greenhouse / Lever / Ashby job boards | Building a perps/futures book → needs derivatives venues and cross-margin |
| Hiring crypto traders / quants | Job boards | Adding crypto coverage → venue and fee-tier decisions coming |
| Hiring execution / FIX / low-latency engineers | Job boards | Connectivity roadmap → API, rate limits, co-location |
| Hiring crypto treasury / ops | Job boards | Collateral pain → off-exchange settlement, custody |
| New digital asset fund (Form D) | SEC EDGAR full-text search | Venue, custody and financing get chosen before launch |
| Named as market maker / AP on a crypto ETF | SEC EDGAR (497, S-1) | Needs hedging liquidity for creations and redemptions |
| Funding or expansion news | News RSS | Fresh capital → new venue and counterparty lineup |
| New license (CFTC/NFA, MiCA, BitLicense) | News RSS | New products allowed → new hedging needs |

Form D filers that aren't on your watchlist are surfaced as **discovered** firms (🆕). That's new pipeline, not just monitoring of accounts you already know.

## How it works

```mermaid
flowchart LR
    W[Watchlist<br/>firms + firm type] --> C
    subgraph C[Collect]
        J[Job boards<br/>Greenhouse · Lever · Ashby]
        E[SEC EDGAR<br/>Form D · ETF filings]
        N[News RSS]
    end
    C --> K[Classify<br/>keyword rules → 8 signal types]
    K --> S[Score<br/>weight × recency decay<br/>+ stacking bonus × firm-type fit]
    S --> B[Brief<br/>Claude or rule-based:<br/>why now · contact · opener]
    B --> R[Report<br/>Markdown + CSV for CRM]
```

**Scoring logic.** One job post is noise. A derivatives hire, an ETF market-maker filing and an execution engineer hire in the same month means the firm is picking venues now.

- Each signal type has a weight (0–40) for how strongly it predicts a near-term venue decision.
- Weights decay with a 14-day half-life, so fresh signals count most.
- Extra signals of the *same* type count for less each time. Each *new* type adds a stacking bonus.
- The total is multiplied by firm-type fit (market makers and HFTs fit a derivatives-heavy venue best) and capped at 100.

All weights, keywords and angles are in [`config/signals.yaml`](config/signals.yaml), so a sales team can tune them without touching code.

## Sample output

From a demo run (fictional firms; see the [full report](examples/sample_report.md), [firm CSV](examples/sample_report.csv) and [signals CSV](examples/sample_signals.csv)):

| Rank | Firm | Type | Score | Signals | Contact |
|---:|---|---|---|---|---|
| 1 | Northline Capital | market maker | `████████░░` 83 | Crypto ETF market maker, Hiring: crypto derivatives, Hiring: execution infra | Head of Trading / Head of Derivatives |
| 2 | Basis Labs | basis trader | `███████░░░` 72 | Funding / expansion, Hiring: crypto derivatives, Hiring: treasury/ops | Head of Trading / Head of Derivatives |
| 3 | Meridian Peak Partners | hedge fund | `███░░░░░░░` 33 | Hiring: treasury/ops, New fund (Form D) | Founder / CIO / COO |
| 6 | Halyard Volatility Fund LP 🆕 | unknown | `██░░░░░░░░` 19 | New fund (Form D) | Founder / CIO / COO |

> **Why now:** Northline Capital is named as a market maker on a crypto ETF, hiring for crypto derivatives and building out execution infrastructure. Three or more independent signals in one window: venue and counterparty decisions are likely being made now. [1] [2] [3]
>
> **Opener:** Saw the Crypto Derivatives Trader - Perpetuals opening — looks like the derivatives book is growing. Desks at that stage usually hit the same two questions early: where the perps depth is, and whether margin nets across spot and futures. Happy to walk through how ExampleX handles cross-margin and API limits for firms like yours. Worth 15 minutes next week?

Each [n] links to the source of that signal. With an Anthropic API key, Claude writes the briefs and openers from the actual signals. Without one, the agent uses rule-based templates (shown above), so anyone who clones the repo can run it.

## Run it

```bash
git clone https://github.com/<you>/trading-firm-trigger-agent
cd trading-firm-trigger-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Demo: no network, no keys
python -m trigger_agent --demo

# 2. Live: edit config/watchlist.yaml first, then
cp .env.example .env        # add SEC_USER_AGENT (and ANTHROPIC_API_KEY if you want Claude briefs)
python -m trigger_agent
python -m trigger_agent --sources jobs,edgar --top 15 --no-llm
```

Every run writes three files to `output/`, and **every signal in every file links to where the agent found it**:

| File | What's in it |
|---|---|
| `triggers-<date>.md` | Ranked report: why now (with numbered source links), angle, signals, opener |
| `triggers-<date>.csv` | One row per firm for CRM import, with the top source and all source URLs |
| `triggers-<date>-signals.csv` | One row per signal: firm, type, title, date, points, source URL |

Live runs link straight to the job posting, the SEC filing folder or the news article. If a source returns no direct link, the agent builds a link to the public search page that surfaces it, so a rep can always click through and check.

Run the tests: `python -m unittest discover -s tests -t .`

## Customize

- **Your targets:** add firms to `config/watchlist.yaml` with their type and job-board token (the slug in their careers URL, e.g. `boards.greenhouse.io/<token>`).
- **Your product:** the angles and openers pitch *ExampleX*, a fictional exchange. Edit `angle` in `signals.yaml` and `SYSTEM_PROMPT` in `trigger_agent/enrich.py` to match what you sell.
- **Your scoring:** change weights, half-life and firm-type fit in `signals.yaml`.

## Project layout

```
config/            watchlist + signal rules (no code)
trigger_agent/
  collectors/      jobs.py · edgar.py · news.py · fixtures.py
  classify.py      raw items → typed signals
  scoring.py       firm-level trigger score
  enrich.py        why-now brief, contact persona, opener (Claude or rules)
  links.py         guarantees a source link on every signal
  report.py        Markdown + CSV output
  cli.py           python -m trigger_agent
fixtures/          fictional demo data
examples/          sample report from the demo
tests/             unit tests for classification and scoring
```

## Roadmap

- [ ] CFTC/NFA registration and MiCA register collectors
- [ ] Push top firms to a CRM (HubSpot / Salesforce / Apollo) with the brief as a note
- [ ] Contact lookup for the named persona
- [ ] Daily scheduled run with a Slack digest
- [ ] Track signal → meeting conversion to re-weight scoring from outcomes

## Notes

Uses public data only. ExampleX and every firm in the demo data are fictional. Respect each source's terms: SEC EDGAR asks for a contact email in the User-Agent and fewer than 10 requests per second.
