# ICP Lead Scoring Engine

A small, configurable engine that scores leads against an ideal customer profile (ICP) and **shows its working**: every score comes with per-criterion points, evidence text and a data-coverage figure, and leads with too little data are left unranked instead of being scored on guesses.

> **Limits you should know**
> - The score is a **prioritisation aid**, not a prediction of who will buy. Weights are set by a person and have not been validated against real outcomes.
> - Demo leads and the example ICP are invented. No client data, no scraping, no network.
> - Missing data is never invented. It is either left out of the score (`reweight`) or counted as no match (`zero`) and always listed.

```mermaid
flowchart LR
  L[leads.csv] --> E[Evaluate each criterion<br/>match / range / keywords]
  C[icp.json<br/>weights, bands] --> E
  E --> M{Field present<br/>and readable?}
  M -- no --> G[Missing list +<br/>lower coverage]
  M -- yes --> P[Points + evidence text]
  G --> S[Score by missing-data mode]
  P --> S
  S --> T{Coverage >= minimum?}
  T -- no --> U[Unranked:<br/>insufficient data]
  T -- yes --> R[Ranked + band]
```

## Quickstart

Python 3.10+, standard library only.

```bash
python -m icp_score rank --config data/icp.json --leads data/leads.csv --out runs/demo
python -m unittest discover -s tests -t . -v
```

Writes `ranking.csv`, `ranking.json` and `explanations.txt`. Demo output:

```
 1  L-001    Northwind Freight Software 100.0  strong fit        coverage 100%
 2  L-004    Oakline Supply Chain       100.0  strong fit        coverage 75%
 3  L-007    Fernhill Fleet              87.5  strong fit        coverage 100%
 4  L-006    Tallis Route Planning       72.2  possible fit      coverage 90%
 5  L-002    Harbor Analytics            38.9  below bands       coverage 90%
 6  L-003    BrightCart                  35.0  below bands       coverage 100%
 -  L-005    Quiet Meadow Labs            0.0  insufficient data coverage 0%
```

## Criteria types

| Type | Scores 1.0 when | Partial |
|---|---|---|
| `match` | value is in `accept` | value in `partial` gets `partial_score` |
| `range` | number inside `min`..`max` | within `soft` of the edge gets 0.5 |
| `keywords` | `any` term found (or share of terms found) | n/a |

## Missing-data modes

| Mode | Effect | Trade-off |
|---|---|---|
| `reweight` (default) | Score only the fields that are known | A lead with gaps can tie a complete one (L-004 above); ties are broken by higher coverage, and coverage is always shown |
| `zero` | Unknown counts as no match | Penalises poor data quality, not poor fit |

Fields that are present but unreadable (for example "about a hundred" in a number field) are treated as missing, not as zero. Leads below `min_coverage` are not ranked.

## Tests

20 tests with hand-computed expected scores, evidence text, missing-data modes, thresholds, tie-breaks, determinism, config validation and the CLI.

## Known limits

- Linear weighted scoring only; no interactions between criteria.
- Keyword matching is whole-word and English-oriented.
- Scores have not been compared with real conversion data.

MIT licence. Part of the [B2B Lead Warriors portfolio](https://tazmir5566.github.io/tazmir5566/).
