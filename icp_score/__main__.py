import argparse
import csv
import json
import sys
from pathlib import Path

from .engine import ConfigError, explain, rank


def main(argv=None):
    ap = argparse.ArgumentParser(prog="icp_score")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rank")
    r.add_argument("--config", required=True)
    r.add_argument("--leads", required=True)
    r.add_argument("--out", help="directory for ranking.csv, ranking.json and explanations.txt")
    a = ap.parse_args(argv)
    try:
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
        with open(a.leads, newline="", encoding="utf-8") as f:
            leads = list(csv.DictReader(f))
        res = rank(leads, cfg)
    except (ConfigError, FileNotFoundError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    text = "\n\n".join(explain(x) for x in res)
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "ranking.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["rank", "lead_id", "company", "score", "band", "coverage", "missing_or_unreadable"])
            for x in res:
                w.writerow([x["rank"] or "", x["lead_id"], x["name"], x["score"], x["band"], x["coverage"], ";".join(x["missing"])])
        (out / "ranking.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        (out / "explanations.txt").write_text(text + "\n", encoding="utf-8")
    for x in res:
        print(f"{x['rank'] or '-':>2}  {x['lead_id']:<8} {x['name']:<26} {x['score']:>5}  {x['band']:<17} coverage {int(x['coverage']*100)}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
