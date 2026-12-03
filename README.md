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

A real run on public data collected on **2 December 2026**: live job-board APIs (Greenhouse, Lever), SEC EDGAR and news. Every signal links to the actual posting, filing or article. See the [full report](examples/sample_report.md), [firm CSV](examples/sample_report.csv) and [signals CSV](examples/sample_signals.csv).

| Rank | Firm | Type | Score | Signals | Contact |
|---:|---|---|---|---|---|
| 1 | DRW | market maker | `█████░░░░░` 50 | Hiring: crypto team, Hiring: execution infra, Hiring: treasury/ops | Head of Trading / Head of Digital Assets |
| 2 | Wintermute | crypto native mm | `███░░░░░░░` 27 | Funding / expansion, Hiring: crypto team, New license | Head of Trading / Head of Digital Assets |
| 3 | Franklin Crypto Liquid Opportunities 🆕 | unknown | `██░░░░░░░░` 24 | New fund (Form D) | Founder / CIO / COO |
| 4 | Jump Trading | hft | `██░░░░░░░░` 17 | Hiring: crypto team, Hiring: treasury/ops | Head of Treasury / COO |
| 5 | Hudson River Trading | hft | `█░░░░░░░░░` 14 | Hiring: execution infra, Hiring: treasury/ops | CTO / Head of Trading Technology |

Akuna Capital was checked too and had no crypto signals, so it's left out. Franklin Crypto Liquid Opportunities wasn't on the watchlist: the agent found its three new Form D filings (onshore, offshore and main fund, filed 9 Nov 2026) and grouped them into one firm.

> **Why now:** DRW is hiring for its crypto team, building out execution infrastructure and staffing up crypto treasury and ops. [[1]](https://job-boards.greenhouse.io/drweng/jobs/8038392) [[2]](https://job-boards.greenhouse.io/drweng/jobs/8246711) [[3]](https://job-boards.greenhouse.io/drweng/jobs/8238250) [[4]](https://job-boards.greenhouse.io/drweng/jobs/8176062) [[5]](https://job-boards.greenhouse.io/drweng/jobs/8096176)
>
> **Opener:** Noticed the Crypto Associate Relationship Manager - Electronic Trading opening. When a firm grows its crypto team, venue choice and fee tier usually get locked in early. I can share what depth and maker economics look like on ExampleX for your style of flow. Open to a quick call?

With an Anthropic API key, Claude writes the briefs and openers from the actual signals. Without one, the agent uses rule-based templates (shown above), so anyone who clones the repo can run it.

## Run it

```bash
git clone https://github.com/<you>/trading-firm-trigger-agent
cd trading-firm-trigger-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Sample: replays the saved snapshot of real data, no network or keys
python -m trigger_agent --sample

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

- **Your targets:** the watchlist ships with DRW, Jump Trading, Hudson River Trading, Wintermute and Akuna Capital (job-board tokens checked 2 Dec 2026). Add firms to `config/watchlist.yaml` with their type and job-board token (the slug in their careers URL, e.g. `boards.greenhouse.io/<token>`).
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
fixtures/          snapshot of real public data used by --sample
examples/          sample report from that snapshot
tests/             unit tests for classification, scoring and links
```

## Roadmap

- [ ] CFTC/NFA registration and MiCA register collectors
- [ ] Push top firms to a CRM (HubSpot / Salesforce / Apollo) with the brief as a note
- [ ] Contact lookup for the named persona
- [ ] Daily scheduled run with a Slack digest
- [ ] Track signal → meeting conversion to re-weight scoring from outcomes

## Notes

Uses public data only. ExampleX, the exchange the openers pitch, is fictional. Job postings in the sample may have closed since the snapshot. Respect each source's terms: SEC EDGAR asks for a contact email in the User-Agent and fewer than 10 requests per second.
