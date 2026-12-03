"""Run with: python -m unittest discover -s tests -t ."""
import unittest
from datetime import date, timedelta

from trigger_agent.classify import canonical_name, classify
from trigger_agent.collectors import collect_fixtures
from trigger_agent.config import load_signal_config, load_watchlist
from trigger_agent.links import ensure_links
from trigger_agent.models import RawItem
from trigger_agent.scoring import score_firms

WATCH = load_watchlist()


def cfg():
    return load_signal_config()


def job(firm, title, days_ago=1):
    return RawItem(firm=firm, source="test", kind="job", title=title, url="",
                   published=date.today() - timedelta(days=days_ago))


class TestClassify(unittest.TestCase):
    def test_ignores_non_crypto_roles(self):
        self.assertEqual(classify([job("DRW", "Equity Options Trader")], cfg(), WATCH), [])

    def test_crypto_derivatives_role(self):
        sigs = classify([job("DRW", "Crypto Options Trader")], cfg(), WATCH)
        self.assertEqual(sigs[0].signal_type, "hiring_crypto_derivatives")

    def test_crypto_native_firm_roles_count_without_crypto_in_title(self):
        sigs = classify([job("Wintermute", "Algorithmic Trader")], cfg(), WATCH)
        self.assertEqual(sigs[0].signal_type, "hiring_crypto_trading")

    def test_drops_items_outside_lookback(self):
        c = cfg()
        old = job("DRW", "Crypto Trader", days_ago=c["lookback_days"] + 1)
        self.assertEqual(classify([old], c, WATCH), [])

    def test_fund_vehicles_group_together(self):
        names = {canonical_name(n) for n in [
            "Example Crypto Fund LP", "Example Crypto Fund Onshore LP", "Example Crypto Fund Offshore Ltd"]}
        self.assertEqual(names, {"Example Crypto Fund"})


class TestScoring(unittest.TestCase):
    def test_stacked_signals_outrank_single_signal(self):
        items = [job("DRW", "Crypto Trader"), job("DRW", "Low Latency Engineer"),
                 job("Akuna Capital", "Crypto Trader")]
        scores = score_firms(classify(items, cfg(), WATCH), WATCH, cfg())
        self.assertEqual(scores[0].firm.name, "DRW")

    def test_recent_beats_stale(self):
        items = [job("DRW", "Crypto Trader", 1), job("Akuna Capital", "Crypto Trader", 60)]
        scores = score_firms(classify(items, cfg(), WATCH), WATCH, cfg())
        self.assertEqual(scores[0].firm.name, "DRW")
        self.assertGreater(scores[0].score, scores[1].score)


class TestRealSample(unittest.TestCase):
    def setUp(self):
        self.items, as_of = collect_fixtures()
        self.cfg = cfg()
        self.cfg["as_of"] = as_of

    def test_every_sample_item_has_a_real_source_link(self):
        self.assertTrue(all(i.url.startswith("https://") for i in self.items))
        self.assertFalse(any("google.com/search" in i.url for i in self.items))

    def test_sample_scores(self):
        scores = score_firms(classify(self.items, self.cfg, WATCH), WATCH, self.cfg)
        self.assertEqual(scores[0].firm.name, "DRW")
        self.assertTrue(any(not s.firm.on_watchlist for s in scores))  # Form D discovery
        self.assertNotIn("Akuna Capital", {s.firm.name for s in scores})  # no crypto roles
        self.assertTrue(all(0 <= s.score <= 100 for s in scores))


class TestLinks(unittest.TestCase):
    def test_missing_link_gets_a_search_link(self):
        item = job("DRW", "Crypto Trader")
        ensure_links([item], {}, demo=False)
        self.assertTrue(item.url.startswith("https://"))

    def test_direct_link_is_kept(self):
        item = job("DRW", "Crypto Trader")
        item.url = "https://example.com/job/1"
        ensure_links([item], {}, demo=False)
        self.assertEqual(item.url, "https://example.com/job/1")


if __name__ == "__main__":
    unittest.main()
