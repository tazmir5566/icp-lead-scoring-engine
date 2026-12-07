# ICP Lead Scoring Engine

<!-- brand:cover -->
![Cover graphic for ICP Lead Scoring Engine: navy background, the B2B Lead Warriors name in teal and a small network of connected points](docs/cover.svg)
<!-- /brand:cover -->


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

20 core tests (plus 6 branding and sample-output tests) with hand-computed expected scores, evidence text, missing-data modes, thresholds, tie-breaks, determinism, config validation and the CLI.

## Known limits

- Linear weighted scoring only; no interactions between criteria.
- Keyword matching is whole-word and English-oriented.
- Scores have not been compared with real conversion data.

MIT licence. Part of the [B2B Lead Warriors portfolio](https://tazmir5566.github.io/tazmir5566/).

<!-- brand:start -->
## Business problem

Lead lists are long and a gut-feel priority order cannot be explained or repeated.

## Approach

A configurable weighted score against an ideal customer profile, with evidence text for each criterion and explicit handling of missing data.

## Sample output (demo)

![Demo output chart for ICP Lead Scoring Engine on synthetic data: lead ranking at a glance, with the figures listed in the table below](docs/sample-output.svg)

The same figures as text (demo, synthetic data; produced by this repository's code, example ICP config, 7 synthetic leads):

| Measure | Value |
| --- | --- |
| Leads scored | 7 |
| Ranked | 6 |
| Left unranked (too little data) | 1 |
| Top score | 100.0 |
| Score out of 100 (ranked leads): L-001 Northwind Freight Software | 100.0 |
| Score out of 100 (ranked leads): L-004 Oakline Supply Chain | 100.0 |
| Score out of 100 (ranked leads): L-007 Fernhill Fleet | 87.5 |
| Score out of 100 (ranked leads): L-006 Tallis Route Planning | 72.2 |
| Score out of 100 (ranked leads): L-002 Harbor Analytics | 38.9 |
| Score out of 100 (ranked leads): L-003 BrightCart | 35.0 |

Regenerate the image with `python -m tools.make_sample_output`; a test fails if the committed image no longer matches what the code produces.

## Features

- Match, range and keyword criteria with weights and bands
- Missing-data modes (reweight or zero) and a minimum-coverage rule
- Per-lead explanation and CSV/JSON/text outputs
- Deterministic ranking with documented tie-breaks

## Test evidence

- Command: `python -m unittest discover -s tests -t . -v`
- 26 automated tests, all passing in a local run on December 8, 2026. The same command runs in GitHub Actions on every push.
- Included: tests that check the sample-output image is reproducible from the code, the cover is accessible, and the README keeps its business links.
- Limitation: Weights are set by a person and have not been validated against real outcomes; the score is a prioritisation aid.

## Client benefits

- Every score can be explained line by line
- Weights are yours to change and re-run
- Leads with too little data are not ranked on guesses

These describe what the method provides on a sample, not results achieved for any client.

## Work with me

Need lead research, data cleaning or CRM-ready enrichment done carefully? [B2B Lead Warriors](https://www.b2bleadwarriors.com/) · [Contact](https://www.b2bleadwarriors.com/contact/) · [Upwork profile](https://www.upwork.com/freelancers/tazmirleadgenerationdatamining)

Upwork figures as of December 8, 2026, from an account screenshot provided by Tazmir Hossain: Top Rated Plus, 99% Job Success, $200K+ earned, 680+ total jobs (all contracts, not only completed ones), 17,500+ hours. This repository is a demonstration on synthetic data, not client work.
<!-- /brand:end -->
