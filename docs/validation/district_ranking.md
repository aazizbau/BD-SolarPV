# District ranking

Use `bdsolar district rank examples/districts.csv` or
`rank_districts("examples/districts.csv")` to compare supplied aggregates.
The caller must establish the same sampling method, units, coverage
denominator, period and physical assumptions for all districts.

## Input contract

Supply a UTF-8 CSV or pandas DataFrame with one row per district. The API
copies the selected columns. It does not edit the caller's frame.

* `district` accepts nonempty text or integer codes. Outer whitespace,
  NUL, missing values and Boolean tokens are invalid. Duplicate checks
  apply Unicode case folding and NFC normalization. Displayed names retain
  their spelling. Bangla names are supported. String codes 01 and 1 are
  distinct. When reading a CSV yourself, preserve district and scenario
  strings and disable pandas' automatic NA-token inference. Lost leading
  zeros cannot be recovered.
* `year` accepts four ASCII digits from 0001 through 9999 or a four-digit
  integer. The usual output is an integer. Years beginning with zero stay
  padded strings. The only alternative is TMY (typical meteorological
  year), case-insensitive and normalized to TMY. Decimal years, floats,
  arbitrary labels and mixed periods are invalid. TMY alone does not
  identify a provider or reference window. Check those separately.
* `scenario` uses the same identifier rules. All rows must share one
  case-sensitive NFC-normalized scenario. Integer identifiers become text.
  The strings true and false in any case are reserved for Boolean detection.
* `coverage` is the fraction of the intended population or area represented.
  Both it and `min_coverage` must be finite and within [0, 1]. The default
  threshold is 0.9. Thresholds cannot be missing.
* Select `reference_yield` (default) or `rooftop_yield` in annual kWh/kWp,
  `capacity_mwp` in MWp or `energy_gwh` in annual GWh. Use underscores in
  headers. Metric arguments also accept hyphens. Only the selected metric
  is evaluated. Require finite nonnegative values, including zero.
* Numeric fields accept numbers and decimal strings including scientific
  notation. Booleans, infinities, whitespace-only fields and invalid text
  fail even on excluded rows. Empty fields, None, pandas NA and floating
  NaN denote missing coverage or metric. Text such as NA or NaN is not a
  numeric missing marker. Use empty CSV fields. Invalid data raises
  ValueError. CLI data errors return exit code 2 and invalid_input JSON on stderr.

## Scoring and interpretation

Eligible rows have a measured metric and positive coverage at or above
the threshold. Zero coverage is always ineligible. Missing and excluded
rows remain visible with missing rank and score (JSON null). The output
repeats the eligible count N in `ranked_count`.

Rank 1 goes to the highest value. Ties share the average of their occupied
positions. For N > 1, let A be the ascending average rank of the same value.

    score = 100 × (A − 1) / (N − 1)

Rows sort by descending performance rank (best first), then district
identifier, with excluded rows last. For N = 1 the sole eligible rank is
1 and the score is missing. For N = 0 all ranks and scores are missing.

| Synthetic district | Coverage | Reference yield | Rank | Score |
| --- | ---: | ---: | ---: | ---: |
| A | 0.98 | 1350 | 1 | 100 |
| B | 0.95 | 1300 | 2 | 0 |
| C | 0.60 | 1400 | — | — |

At the default threshold, C has the highest supplied yield but insufficient
coverage. B's zero score means lowest eligible yield. With three eligible
values 10, 10 and 0 the two leaders share rank 1.5 and score 75. The
measured zero still ranks third. If everyone ties, each score is 50
when there are at least two eligible districts.

These are **relative scores**, neither probabilities nor absolute solar
potential. Changing the comparison group can change scores without changing
any district's yield. No district registry, national coverage, source
verification, uncertainty estimates or spatial aggregation is provided.

Run `python -m pytest -q tests/test_district_ranking.py` offline to reproduce
the input checks, worked rankings and CLI contract.
