import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from icp_score.__main__ import main
from icp_score.engine import ConfigError, explain, rank, score_lead, validate_config

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "data/icp.json").read_text())
with open(ROOT / "data/leads.csv", newline="") as f:
    LEADS = {r["lead_id"]: r for r in csv.DictReader(f)}


def cfg(**kw):
    c = copy.deepcopy(CFG)
    c.update(kw)
    return c


class Scoring(unittest.TestCase):
    def test_full_match_is_100(self):
        r = score_lead(LEADS["L-001"], CFG)
        self.assertEqual((r["score"], r["coverage"], r["band"]), (100.0, 1.0, "strong fit"))

    def test_hand_computed_partial_scores(self):
        # L-007: industry 30 + size just outside range 25*0.5 + region 15 + title 20 + signal 10 = 87.5
        self.assertEqual(score_lead(LEADS["L-007"], CFG)["score"], 87.5)
        # L-003: size 25 only (350 in range); industry 0, region 0, title 0, signal 'expansion' 10 => 35
        self.assertEqual(score_lead(LEADS["L-003"], CFG)["score"], 35.0)

    def test_evidence_text_present_for_every_part(self):
        r = score_lead(LEADS["L-007"], CFG)
        self.assertEqual(len(r["parts"]), 5)
        by = {p["id"]: p for p in r["parts"]}
        self.assertIn("just outside", by["size"]["evidence"])
        self.assertIn("operations", by["title"]["evidence"])
        for p in r["parts"]:
            self.assertTrue(p["evidence"])

    def test_points_sum_matches_score_when_all_observed(self):
        r = score_lead(LEADS["L-007"], CFG)
        total_w = sum(c["weight"] for c in CFG["criteria"])
        self.assertAlmostEqual(sum(p["points"] for p in r["parts"]) / total_w * 100, r["score"], places=1)

    def test_thousands_separator_parsed(self):
        by = {p["id"]: p for p in score_lead(LEADS["L-006"], CFG)["parts"]}
        self.assertEqual(by["size"]["points"], 0.0)
        self.assertIn("1,200".replace(",", ""), by["size"]["evidence"].replace(",", ""))

    def test_unreadable_number_is_not_scored_as_zero_observation(self):
        lead = dict(LEADS["L-001"], employees="about a hundred")
        r = score_lead(lead, CFG)
        by = {p["id"]: p for p in r["parts"]}
        self.assertEqual(by["size"]["status"], "unreadable")
        self.assertIn("size", r["missing"])
        self.assertLess(r["coverage"], 1.0)


class MissingData(unittest.TestCase):
    def test_modes(self):
        lead = LEADS["L-004"]  # employees missing (weight 25 of 100)
        self.assertEqual(score_lead(lead, cfg(missing="reweight"))["score"], 100.0)
        self.assertEqual(score_lead(lead, cfg(missing="zero"))["score"], 75.0)

    def test_missing_listed_and_coverage(self):
        r = score_lead(LEADS["L-004"], CFG)
        self.assertEqual(r["missing"], ["size"])
        self.assertEqual(r["coverage"], 0.75)

    def test_blank_lead_not_ranked(self):
        r = score_lead(LEADS["L-005"], CFG)
        self.assertEqual((r["ranked"], r["band"], r["coverage"]), (False, "insufficient data", 0.0))

    def test_threshold_respected(self):
        r = score_lead(LEADS["L-004"], cfg(min_coverage=0.8))
        self.assertFalse(r["ranked"])


class Ranking(unittest.TestCase):
    def setUp(self):
        self.res = rank(list(LEADS.values()), CFG)

    def test_order_and_ranks(self):
        self.assertEqual([r["lead_id"] for r in self.res], ["L-001", "L-004", "L-007", "L-006", "L-002", "L-003", "L-005"])
        self.assertEqual([r["rank"] for r in self.res], [1, 2, 3, 4, 5, 6, None])

    def test_tie_broken_by_coverage_then_id(self):
        top = self.res[:2]
        self.assertEqual([t["score"] for t in top], [100.0, 100.0])
        self.assertGreater(top[0]["coverage"], top[1]["coverage"])

    def test_unranked_never_above_ranked(self):
        zero_score_ranked = [dict(lead_id="X-1", company="x", industry="x", employees="5", country="x", contact_title="x", recent_signal="x")]
        res = rank(zero_score_ranked + [LEADS["L-005"]], CFG)
        self.assertEqual([r["lead_id"] for r in res], ["X-1", "L-005"])

    def test_deterministic(self):
        again = rank(list(reversed(list(LEADS.values()))), CFG)
        self.assertEqual([r["lead_id"] for r in again], [r["lead_id"] for r in self.res])

    def test_explanation_mentions_each_criterion(self):
        text = explain(self.res[0])
        for cid in ("industry", "size", "region", "title", "signal"):
            self.assertIn(cid, text)
        self.assertIn("Not ranked", explain(self.res[-1]))


class Config(unittest.TestCase):
    def test_demo_config_valid(self):
        validate_config(CFG)

    def test_bad_configs(self):
        bad = [
            {},
            cfg(criteria=[]),
            cfg(missing="guess"),
            cfg(criteria=[{"id": "a", "field": "f", "weight": 0, "type": "match", "accept": ["x"]}]),
            cfg(criteria=[{"id": "a", "field": "f", "weight": 1, "type": "bogus"}]),
            cfg(criteria=[{"id": "a", "field": "f", "weight": 1, "type": "range"}]),
            cfg(criteria=[{"id": "a", "field": "f", "weight": 1, "type": "match", "accept": ["x"]}] * 2),
            cfg(bands=[{"name": "low", "min": 10}, {"name": "high", "min": 90}]),
        ]
        for b in bad:
            with self.assertRaises(ConfigError, msg=str(b)[:60]):
                validate_config(b)

    def test_weights_change_ranking(self):
        c = cfg()
        for crit in c["criteria"]:
            crit["weight"] = 100 if crit["id"] == "size" else 1
        res = {r["lead_id"]: r for r in rank(list(LEADS.values()), c)}
        self.assertGreater(res["L-003"]["score"], 80)  # size dominates; BrightCart is in range


class Cli(unittest.TestCase):
    def test_outputs(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(main(["rank", "--config", str(ROOT / "data/icp.json"), "--leads", str(ROOT / "data/leads.csv"), "--out", t]), 0)
            with open(Path(t) / "ranking.csv") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(rows[0]["lead_id"], "L-001")
            self.assertEqual(rows[-1]["rank"], "")
            self.assertTrue((Path(t) / "explanations.txt").read_text().startswith("L-001"))
            self.assertEqual(len(json.loads((Path(t) / "ranking.json").read_text())), 7)

    def test_bad_config_returns_2(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "c.json"
            p.write_text("{}")
            self.assertEqual(main(["rank", "--config", str(p), "--leads", str(ROOT / "data/leads.csv")]), 2)


if __name__ == "__main__":
    unittest.main()
