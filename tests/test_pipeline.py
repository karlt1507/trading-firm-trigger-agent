"""Run with: python -m pytest  (or python -m unittest)"""
import unittest
from datetime import date, timedelta

from trigger_agent.classify import classify
from trigger_agent.collectors import collect_fixtures
from trigger_agent.links import ensure_links
from trigger_agent.config import load_signal_config, load_watchlist
from trigger_agent.models import RawItem
from trigger_agent.scoring import score_firms

CFG = load_signal_config()
WATCH = load_watchlist()


def job(firm, title, days_ago=1):
    return RawItem(firm=firm, source="test", kind="job", title=title, url="",
                   published=date.today() - timedelta(days=days_ago))


class TestClassify(unittest.TestCase):
    def test_ignores_non_crypto_roles(self):
        self.assertEqual(classify([job("Northline Capital", "Equity Options Trader")], CFG), [])

    def test_derivatives_beats_generic_crypto(self):
        sigs = classify([job("Northline Capital", "Crypto Derivatives Trader")], CFG)
        self.assertEqual(sigs[0].signal_type, "hiring_crypto_derivatives")

    def test_drops_items_outside_lookback(self):
        old = job("Northline Capital", "Crypto Derivatives Trader", days_ago=CFG["lookback_days"] + 1)
        self.assertEqual(classify([old], CFG), [])


class TestScoring(unittest.TestCase):
    def test_stacked_signals_outrank_single_signal(self):
        items = [
            job("Northline Capital", "Crypto Derivatives Trader"),
            job("Northline Capital", "Low Latency Execution Engineer"),
            job("Copperleaf Securities", "Crypto Derivatives Trader"),
        ]
        scores = score_firms(classify(items, CFG), WATCH, CFG)
        self.assertEqual(scores[0].firm.name, "Northline Capital")

    def test_recent_beats_stale(self):
        items = [job("Northline Capital", "Crypto Derivatives Trader", 1),
                 job("Market Maker Co", "Crypto Derivatives Trader", 40)]
        scores = score_firms(classify(items, CFG), WATCH, CFG)
        self.assertGreater(scores[0].score, scores[1].score)

    def test_demo_ranks_and_discovers(self):
        scores = score_firms(classify(collect_fixtures(), CFG), WATCH, CFG)
        self.assertEqual(scores[0].firm.name, "Northline Capital")
        self.assertTrue(any(not s.firm.on_watchlist for s in scores))
        self.assertTrue(all(0 <= s.score <= 100 for s in scores))


class TestLinks(unittest.TestCase):
    def test_every_signal_has_a_source_link(self):
        items = collect_fixtures()
        ensure_links(items, {}, demo=True)
        sigs = classify(items, CFG)
        self.assertTrue(sigs)
        self.assertTrue(all(s.url.startswith("https://") for s in sigs))

    def test_direct_link_is_kept(self):
        item = job("Northline Capital", "Crypto Derivatives Trader")
        item.url = "https://example.com/job/1"
        ensure_links([item], {}, demo=False)
        self.assertEqual(item.url, "https://example.com/job/1")


if __name__ == "__main__":
    unittest.main()
