"""Regenerates docs/sample-output.svg from this repository's own code and synthetic data (no network, no randomness)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.brand_svg import sample_output  # noqa: E402

import csv
import json

from icp_score.engine import rank


def data():
    cfg = json.loads((ROOT / "data/icp.json").read_text(encoding="utf-8"))
    with open(ROOT / "data/leads.csv", newline="", encoding="utf-8") as f:
        res = rank(list(csv.DictReader(f)), cfg)
    ranked = [r for r in res if r["ranked"]]
    return dict(title="Lead ranking at a glance", source_note="example ICP config, 7 synthetic leads",
                stats=[("Leads scored", len(res)), ("Ranked", len(ranked)), ("Left unranked (too little data)", len(res) - len(ranked)), ("Top score", ranked[0]["score"])],
                bars=[(f"{r['lead_id']} {r['name']}", r["score"]) for r in ranked], bars_title="Score out of 100 (ranked leads)")


def build():
    return sample_output(**data())


if __name__ == "__main__":
    (ROOT / "docs" / "sample-output.svg").write_text(build(), encoding="utf-8")
    print("wrote docs/sample-output.svg")
