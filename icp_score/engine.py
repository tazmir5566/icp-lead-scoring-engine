"""Weighted ICP scoring with evidence and explicit missing-data handling.

Config shape (see data/icp.json):
  criteria: [{id, field, weight, type, ...}]
    type "match":  value in `accept` -> 1.0, in `partial` -> `partial_score`, else 0.0
    type "range":  numeric; inside [min, max] -> 1.0, within `soft` of the edge -> 0.5, else 0.0
    type "keywords": share of `terms` found in the text field (any hit -> 1.0 when `any` is true)
  missing: "reweight" (default: score only what is known) | "zero" (unknown counts as no match)
  min_coverage: share of total weight that must be observed for a lead to be ranked as `scored`
  bands: [{name, min}] descending
"""
import re

MISSING = ("reweight", "zero")


class ConfigError(ValueError):
    pass


def validate_config(cfg):
    crit = cfg.get("criteria")
    if not crit:
        raise ConfigError("config needs a non-empty 'criteria' list")
    ids = set()
    for c in crit:
        for k in ("id", "field", "weight", "type"):
            if k not in c:
                raise ConfigError(f"criterion missing {k!r}: {c}")
        if c["id"] in ids:
            raise ConfigError(f"duplicate criterion id {c['id']!r}")
        ids.add(c["id"])
        if not isinstance(c["weight"], (int, float)) or c["weight"] <= 0:
            raise ConfigError(f"weight for {c['id']!r} must be a positive number")
        t = c["type"]
        if t == "match" and "accept" not in c:
            raise ConfigError(f"{c['id']!r}: match needs 'accept'")
        if t == "range" and not ("min" in c or "max" in c):
            raise ConfigError(f"{c['id']!r}: range needs 'min' and/or 'max'")
        if t == "keywords" and not c.get("terms"):
            raise ConfigError(f"{c['id']!r}: keywords needs 'terms'")
        if t not in ("match", "range", "keywords"):
            raise ConfigError(f"{c['id']!r}: unknown type {t!r}")
    if cfg.get("missing", "reweight") not in MISSING:
        raise ConfigError(f"missing must be one of {MISSING}")
    bands = cfg.get("bands", [])
    if [b["min"] for b in bands] != sorted((b["min"] for b in bands), reverse=True):
        raise ConfigError("bands must be listed from highest min to lowest")
    return cfg


def _blank(v):
    return v is None or str(v).strip() == ""


def _eval(c, raw):
    """Return (score 0..1, evidence text) for a present value."""
    t = c["type"]
    if t == "match":
        v = str(raw).strip().lower()
        if v in [x.lower() for x in c["accept"]]:
            return 1.0, f"{raw!r} is an accepted value"
        if v in [x.lower() for x in c.get("partial", [])]:
            return float(c.get("partial_score", 0.5)), f"{raw!r} is a partial match"
        return 0.0, f"{raw!r} is not in the accepted values"
    if t == "range":
        try:
            n = float(str(raw).replace(",", ""))
        except ValueError:
            return None, f"{raw!r} is not a number"
        lo, hi, soft = c.get("min"), c.get("max"), c.get("soft", 0)
        if (lo is None or n >= lo) and (hi is None or n <= hi):
            return 1.0, f"{n:g} is inside the target range"
        d = (lo - n) if (lo is not None and n < lo) else (n - hi)
        if d <= soft:
            return 0.5, f"{n:g} is just outside the range (within {soft:g})"
        return 0.0, f"{n:g} is outside the target range"
    text = str(raw).lower()
    found = [w for w in c["terms"] if re.search(r"\b" + re.escape(w.lower()) + r"\b", text)]
    if c.get("any"):
        return (1.0 if found else 0.0), (f"found: {', '.join(found)}" if found else "none of the terms found")
    return len(found) / len(c["terms"]), f"found {len(found)} of {len(c['terms'])} terms" + (f": {', '.join(found)}" if found else "")


def score_lead(lead, cfg):
    mode = cfg.get("missing", "reweight")
    total_w = sum(c["weight"] for c in cfg["criteria"])
    parts, earned, observed_w = [], 0.0, 0.0
    for c in cfg["criteria"]:
        raw = lead.get(c["field"])
        if _blank(raw):
            parts.append({"id": c["id"], "weight": c["weight"], "status": "missing", "points": 0.0,
                          "evidence": f"field {c['field']!r} is empty"})
            continue
        s, ev = _eval(c, raw)
        if s is None:
            parts.append({"id": c["id"], "weight": c["weight"], "status": "unreadable", "points": 0.0, "evidence": ev})
            continue
        observed_w += c["weight"]
        pts = s * c["weight"]
        earned += pts
        parts.append({"id": c["id"], "weight": c["weight"], "status": "scored", "points": round(pts, 3), "evidence": ev})
    coverage = observed_w / total_w
    if mode == "reweight":
        score = 100 * earned / observed_w if observed_w else 0.0
    else:  # "zero"
        score = 100 * earned / total_w
    unobserved = [p["id"] for p in parts if p["status"] != "scored"]
    ranked = coverage >= cfg.get("min_coverage", 0.5)
    band = "insufficient data"
    if ranked:
        band = next((b["name"] for b in cfg.get("bands", []) if score >= b["min"]), "below bands")
    return {"score": round(score, 1), "coverage": round(coverage, 2), "ranked": ranked, "band": band,
            "missing": unobserved, "parts": parts}


def rank(leads, cfg, id_field="lead_id"):
    validate_config(cfg)
    out = []
    for lead in leads:
        r = score_lead(lead, cfg)
        r["lead_id"] = lead.get(id_field, "")
        r["name"] = lead.get("company", "")
        out.append(r)
    # Ranked leads first by score desc, coverage desc, id asc. Insufficient-data leads follow, never mixed in.
    out.sort(key=lambda r: (not r["ranked"], -r["score"], -r["coverage"], r["lead_id"]))
    pos = 0
    for r in out:
        if r["ranked"]:
            pos += 1
            r["rank"] = pos
        else:
            r["rank"] = None
    return out


def explain(r):
    lines = [f"{r['lead_id']} {r['name']}: score {r['score']} ({r['band']}), data coverage {int(r['coverage']*100)}%"]
    for p in r["parts"]:
        lines.append(f"  - {p['id']:<10} {p['status']:<10} {p['points']:>6}/{p['weight']:<4} {p['evidence']}")
    if not r["ranked"]:
        lines.append("  Not ranked: too little data to score fairly.")
    return "\n".join(lines)
