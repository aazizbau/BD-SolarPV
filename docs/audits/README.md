# Audit follow-up

The [original audit](01_codebase_audit.md) records findings at its reviewed
revision. Follow-up evidence belongs here without changing that report.

## Steps 1.8 and 1.9.2 — Acceptance and preparation

The [maintainer decisions](../development/maintainer_decisions.md) record
the restricted R07, R08 and R12 approvals for RC1. See the
[updated risk register](04_v0.3.0_residual_risk_register.md) and
[0.3.0 preparation notes](../development/v0.3.0_notes.md). Earlier reports
describe their original review boundaries. Final review remains pending.

## Step 1.7E.5b — Corrective verification

The [reassessment](08_v0.3.0_corrective_reassessment.md) verifies R12-01
and R12-02 at `f9588ad`. Both count within R12, which remains open pending
exact candidate evidence and maintainer approval.

## Step 1.7E.5a — Derived scenario integrity

R12-01 is corrected within the editable-project scope. At `a3d650c`,
all 13 initial rejection tests failed. After editing the verified Dhaka
capacity from 5 to 10 kWp, replay refused the change but a 23° sweep gave
12.699989825835488 kWh. Site assessment also accepted the edited object.
Both operations used dataclass replacement, losing private identity.

The shared guard in api.py validates the scenario first, then rejects
verified objects before replacement or production. Tests in
`tests/test_derived_scenario_integrity.py` cover input edits, damaged
files, validation order, replay, exports, CLI and numerical agreement.
All 37 dedicated cases passed in both Windows Python 3.12 environments.
The local suite passed 1,303 with four symlink privilege skips. Isolated
minimum core passed 1,243 with 64 skips (60 optional and four symlink)
and a pandas deprecation warning. The Dhaka reference retained
6.349994912917744 kWh and 1.2699989825835487 kWh/kWp. Editable results at
0°, 23° and 35° matched separate simulations at each tilt.
See [editable-copy migration](../validation/cache_integrity.md).
The [original assessment](07_v0.3.0_final_engineering_audit.md) remains
historical. R12 is open pending candidate review and approval.

## Step 1.7E.5 — Final engineering assessment

The [27 December R08 sign-off and build hashes](../development/maintainer_decisions.md)
close R08 only for the reviewed development baseline through
`573eefb98d100a51bc5a5c010970dc24dde0c967`. Repeat privacy and redistribution
verification on the exact final candidate. R12 remains open.
The [engineering audit](07_v0.3.0_final_engineering_audit.md) records 22 closed,
3 partial, 4 open and 9 deferred decisions.

## Step 1.7E.4c — Redistribution review

The [27 December sign-off](../development/maintainer_decisions.md) closes
R07 only for the two reviewed revisions and three development archives
identified there. Repeat privacy verification on the exact final candidate.
The [redistribution review](06_v0.3.0_redistribution_review.md) originally left
R08 open pending evidence and maintainer decision. R12 remains open.

## Step 1.7E.4b — Privacy and scope decisions

The [maintainer record](../development/maintainer_decisions.md) approves
scope and accepts conditional deferrals. The [privacy review](05_v0.3.0_privacy_review.md)
records evidence at `c2d023a`. R07 was open at assessment time.
Follow the [handling guide](../development/privacy_and_data_handling.md)
before sharing. R08 and R12 remain outstanding.

## Step 1.7E.4 — Residual review

The [risk register](04_v0.3.0_residual_risk_register.md) reconciles the
23 original findings and three readiness findings at `817eaf0`. Twenty
are closed within scope, three partial, two open and one deferred
under the accepted restrictions. Twelve additional decisions cover broader risks and release
duties. The [approved milestone scope](../development/v0.3.0_scope.md)
holds approval pending privacy, redistribution and candidate review.

## E-03 — Closed for numerical PV sizing

At `6c9551c`, temporary Dhaka copies with pvlib 0.16.1 reproduced
[E-03](03_v0.3.0_readiness_audit.md). All 15 initial rejection tests
failed across JSON, YAML and direct scenarios.

| Changed input (other values as in Dhaka) | Original behaviour |
| --- | --- |
| Expanded integer capacity of 10^310 kWp | Float conversion overflow, CLI traceback and exit 1 |
| 1e306 kWp | Infinite DC watts, late generic PV output error |
| Ratio 1e-320 | Infinite AC rating, successful zero generation |
| Ratio 2.83e-305 | Finite AC rating but infinite DC limit, successful zero generation |
| 1e-310 kWp and ratio 1e308 | AC rating rounded to zero, successful zero generation |

Step 1.7E.3 checks [each sizing stage](../validation/pv_physics.md#numerical-sizing-limits).
`tests/test_pv_sizing_validation.py` covers pre-pvlib rejection, cache and
sweep paths, CLI diagnostics, export preservation and positive controls.
On Windows with Python 3.12 all 60 new cases passed. The expanded suite
passed 1,266 with four symlink privilege skips. Isolated minimum core
passed 1,206 with 64 skips (optional features and symlinks). Both retained
6.349994912917744 kWh and 1.2699989825835487 kWh/kWp for synthetic Dhaka.
This evidence addresses numerical handling only.

## E-02 — Closed for interval and yield consistency

Step 1.7E.2 reproduced [E-02](03_v0.3.0_readiness_audit.md) at
`32640837d202af2741fc6a0f5b6830d0c41b0bfe`. All 22 initial rejection
cases failed. Both staging and independent verification with matching
hashes accepted negative or contradictory power, negative POA, swapped
energy and load flows, simultaneous exchanges and incorrect yield.

The [final suite](../../tests/test_export_scientific_consistency.py)
includes diagnostics, controls and numerical boundaries. It produced
128 failures and 28 passes on the original revision and 156 passes after
correction. The full local Windows suite passed 1,206 tests with four
existing symlink privilege skips. Rejected edits preserved marked and
legacy files byte-for-byte. Valid Dhaka AC energy remained
6.349994912917744 kWh, with yield 1.2699989825835487 kWh/kWp.

See [safe exports](../validation/safe_exports.md) for arithmetic tolerances
and [energy balance](../validation/energy_balance_billing.md) for the
current no-storage equations. These checks do not reproduce the full
model or establish field accuracy. See the separate E-03 follow-up above.

## E-01 — Closed for file-based scenario parsing

Step 1.7E.1 reproduced [E-01](03_v0.3.0_readiness_audit.md) at
`f2046a0e3b6a232fb2deaee26b30110296087af2`. JSON, YAML and YML all
accepted 5 followed by 10 kWp and replayed 12.699989825835488 kWh.
Reversing the declarations gave 6.349994912917744 kWh. Identical
repetitions of all twelve tested keys were also accepted.

All 45 initial rejection tests failed before implementation. The final
[100-case suite](../../tests/test_scenario_duplicate_keys.py) produced
95 failures and five passes on a disposable copy of the original commit.
All 100 passed after correction. The Windows CPython 3.12 suite passed
1,050 tests with four existing symlink privilege skips. CLI run and cache
returned invalid_input (2) with empty stdout and no publication for each
ambiguous file format. Desktop error handling passed offscreen. Valid
Dhaka generation remained 6.349994912917744 kWh.

The [input policy](../validation/scenario_input_integrity.md) covers
strict decoding, scalar aliases and the limits of previously normalized
data. Existing snapshots cannot reveal declarations discarded before
creation. This closes E-01 only. E-02 and E-03 remain unchanged.

## DOC-001 and DOC-002 — Closed for local documentation and portability

Step 1.7D reproduced 17 broken links to 13 missing source archive targets
at `71511d0`, two in wheel notices and 22 standalone relative references
per metadata README. The [distribution review](../validation/documentation_consistency.md)
records zero after correction. The course index pins checkout-only notebooks.
The README explains where examples live, paths, private metadata and transfer.

On Windows CPython 3.12 a fresh checkout copy, wheel and source installation
each reproduced 6.349994912917744 kWh. Both installed packages passed
API and CLI replay after caching an absolute weather path and moving the
pair. The stored reference was the adjacent hash-named CSV. Offline link
checks do not guarantee future GitHub availability or heading stability.

## ARCH-003 — Closed for local single-writer exports and caching

Step 1.7C.1 reproduced mixed results after a failed second export and
overwritten scenario and weather inputs at `6b748f6`. Both regressions
now pass. Result exports reject known source collisions, validate staged
files, publish a hash manifest last and restore previous files on handled
replacement failures. Failed recovery retains backups for manual repair.
See [safe exports](../validation/safe_exports.md) for verification and
crash and concurrency limits. At `a8a05e7`, partial CSV and JSON writes
both blocked cache retries. Step 1.7C.2 verifies staged pairs and publishes
complete files exclusively, weather first. Injected write and publication
failures now allow retry. Conflicts require explicit recovery.

## ARCH-005 — Closed for explicit verified replay

At `a8a05e7`, changing cached capacity from 5 to 10 kWp retained the
original filename and ordinary replay accepted the edit. Step 1.7C.2 adds
`load_snapshot` and `run --snapshot`. Tests reject altered JSON, CSV and
in-memory inputs, preserve ordinary editing and reproduce the relocated
Dhaka result offline. See [cache integrity](../validation/cache_integrity.md).
Windows symlink creation required unavailable privileges in local testing.

## GIS-002 — Closed for local WGS84 footprint queries

At `04043a2`, the initial 21 cases produced 18 failures and three passes.
The reader accepted null, blank, padded, Boolean and other unstable IDs,
projected or out-of-range positions and implicit ring closure. Missing IDs
and missing or null feature arrays leaked KeyError or TypeError. Broken
JSON, an empty root object and Point geometry already raised ValueError.

Step 1.7B validates [building footprints](../validation/building_footprints.md)
before selection. The [tests](../../tests/test_building_footprints.py)
cover every ring and component, holes and their boundaries, overlapping
features, shared edges, Unicode IDs, coordinates in known order and empty
collections. The synthetic queries returned A, A and B together, B, and
no match. Ambiguity still requires a caller decision. A plausible numeric
range cannot verify the actual CRS or coordinate order.

On Windows CPython 3.12, all 880 tests passed locally. A separate
compatibility run covered 124 footprint and 131 district cases. With
the geo extra all 255 passed. Core passed 235 and skipped only the
20 Shapely-dependent tests. The two-hour Dhaka example remained at
6.349994912917744 kWh AC.

## ARCH-002 — Footprint errors resolved, broader review open

On the same baseline an unknown geometry type leaked GeometryTypeError
and a subprocess traceback with exit 1. The site CLI now reports malformed
footprints as invalid_input (2) and an unavailable geometry engine as
dependency (3). Subprocess tests verify empty stdout and JSON stderr for
both categories. A separate test checks that an unrelated runtime failure
propagates instead of being classified as a missing dependency.

This addresses the footprint path only. Other commands and future provider
adapters still need explicit error-boundary review. The shared CLI handler
still groups several built-in exceptions as invalid input, and the UI
uses a chained import failure. No package-wide error taxonomy is claimed.

## GIS-001 — Closed for supplied district aggregates

At baseline `482b73a`, four regression cases failed because ranking accepted
A and space-prefixed A together, a bogus year, Boolean coverage and an
all-space scenario. Step 1.7A validates [district inputs](../validation/district_ranking.md)
before scoring, including Unicode identity, one calendar year or TMY, a
shared scenario, positive eligible coverage and nonnegative physical metrics.

On Windows CPython 3.12, all 99 [district tests](../../tests/test_district_ranking.py)
and all 724 tests overall passed. CSV and DataFrame tests cover leading
zeros, Bangla, missing observations, thresholds, ties and immutability.
Invalid CLI data produced invalid_input JSON and exit code 2. The synthetic
example retained scores 100 and 0 for A and B, with C unranked. Registry
membership, spatial completeness and source comparability remain unverified.

### Step 1.7A.1 — Additional CSV and threshold findings

Independent verification after Step 1.7A exposed ambiguous headers, short
records, implicit index inference and coverage comparisons rounded to floats.
The final district suite against `0e3a7f2` reproduced 24 failures with 107
passes. Some malformed forms were already rejected. The follow-up validates
headers and logical row widths before constructing a table, checks supplied
DataFrame labels and shares the weather reader's quoting and NUL safeguards.
Exact decimal eligibility precedes conversion to the public float column.
The [ranking contract](../validation/district_ranking.md) records the float
policy and examples on either side of the inclusive threshold.

All 131 district tests (99 existing and 32 additional) and all 756 project
tests passed locally on Windows CPython 3.12. GIS-001 remains closed for
these supplied aggregates. Previously rounded inputs and structural errors
already concealed by an external CSV parser cannot be reconstructed.

## PKG-001 — Closed for the current wheel and source distribution

Following the [Step 1.6A review](02_licensing_and_redistribution.md),
MD ABDUL AZIZ BHUIYAN confirmed personal project status and approved
[component terms](../../LICENSING.md) on 26 December 2026. Step 1.6B applies
BSD-3-Clause to original software, CC-BY-4.0 to original documentation
and CC0-1.0 only to registered original synthetic data within that authority.
Research datasets require individual review.

On Windows CPython 3.12, the direct wheel, sdist and wheel rebuilt from
that sdist carried six matching License-File entries and byte-identical
notices. The mixed payloads intentionally have no static License-Expression.
The official CFF 1.2.0 schema accepted the software citation.

Step 1.6C [traced the residential fixture](../licensing/pysam_fixture_provenance.md)
to the pinned SAM 2026.7.3 and PySAM 8.0.0 releases. All 148 raw PySAM
inputs matched the generated Cashloan defaults. All 147 configured fields
matched the fixture. No exception specific to those inputs was identified.
Both complete BSD notices are retained in [third-party notices](../../THIRD_PARTY_NOTICES.md).

The [GitHub licence API](https://api.github.com/repos/aazizbau/BD-SolarPV/license?ref=0544df9)
reported BSD-3-Clause for the root LICENSE at 0544df9. Blob
`bf84cf6bc16aa7227efc5795629e401e555ec226` matched the checkout.
This detection covers the root software licence only.

Local verification passed 625 tests. The direct wheel, source archive and
rebuilt wheel passed the metadata and six-file content checks with both
upstream notices. The source archive includes the provenance review and
fixture. Neither wheel contains the fixture. Repeat the [release checks](../licensing/release_checklist.md)
for changed inputs and bundled products.

## PKG-002 — Open, partially addressed

Step 1.4.1 adds [independent installation checks](../validation/package_installation.md)
for wheel and sdist, each with core and `[all]` requirements. Each check
exercises installed imports, package provenance, dependency consistency
and the offline Dhaka API and CLI outside the checkout.

Local evidence for 0.3.0.dev0 on Windows with CPython 3.12.16 covers
both profiles and both artifacts. All four passed. Both source checks
were repeated with unique archive URLs to confirm independent builds.

Step 1.4.2 passed the [12-job matrix](../validation/python_compatibility.md)
for Windows and Ubuntu on CPython 3.12, 3.13 and 3.14.
[Run 51052844446](https://github.com/aazizbau/BD-SolarPV/actions/runs/51052844446)
at `a9c707bce25f8c54897903f1816ff36b50e4ea05` passed all 24 clean installs.
Each core job passed 351 tests with three expected skips. Each expanded
job passed 354 tests.

Step 1.4.3A adds four [individual-extra checks](../validation/optional_dependencies.md)
on Ubuntu CPython 3.12. Local Windows CPython 3.12.16 verification passed
all eight individual wheel and source installs, including functional checks.
[Run 51056474367](https://github.com/aazizbau/BD-SolarPV/actions/runs/51056474367)
at `a3ed2f1491f605876981d0983e6c85bb2eef0685` passed all 16 jobs and
32 clean installations, including all four individual Ubuntu profiles.

Step 1.4.3B adds [minimum core verification](../validation/minimum_dependencies.md)
for Ubuntu Python 3.12. [Run 51319554260](https://github.com/aazizbau/BD-SolarPV/actions/runs/51319554260)
at `eb92d2884453c33fcea3bda59eb931d751c87242` passed all 17 jobs and
34 independent installations, verified all six minimum pins and returned
identical Dhaka summaries across the 34 checks. On Windows Python 3.12.16,
351 tests passed with three expected skips and both constrained artifacts
passed. PyYAML 6.0.1 was tested instead of the declared 6.0 floor because
6.0 lacks a matching wheel. Optional dependency floors,
broader combinations of extras and other supported Python minors remain open.

## FIN-003 — Closed for the reported overflow and export failures

Step 1.5.1 reproduced non-finite totals and charges and signed and unsigned
load wraparound. [Energy and billing validation](../validation/energy_balance_billing.md)
covers finite aggregation, monetary products, savings and rejection before
export. The API raises ValueError and the CLI returns invalid_input with
exit code 2. Regression tests check fresh and existing output directories.

[Step 1.5.1 run 51325196607](https://github.com/aazizbau/BD-SolarPV/actions/runs/51325196607)
at `fbb4dfa29d3830ea2d702826c91629131ca8ff14` passed all 17 jobs and
34 clean installations with identical Dhaka summaries. Expanded jobs
passed 422 tests each. Core jobs passed 419 with three expected skips.

## TEST-002 — Closed for the specified regression coverage

Step 1.5.1 covers interval conservation, missing loads and prices, hand-worked
bills and seeded decimal references. Step 1.5.2 adds the
[explicit PySAM fixture and independent NPV checks](../validation/financial_regression.md).
The 25-year annual benefit of 100 produced an incremental NPV of
977.5018635061715 against 977.5018635061669 rounded from Decimal.
This closes the regression gap without validating the full financial model.

[Step 1.5.2 run 51328302981](https://github.com/aazizbau/BD-SolarPV/actions/runs/51328302981)
at `f6712520c4413e51f79d4bccb0685b5932ce70b0` passed 17 jobs and 34
independent installations. Expanded jobs passed 452 tests and core jobs
passed 420 with 32 expected skips. All eight sensitivities agreed with
the analytical references within about 9.3e−12 absolute incremental NPV error.

## FIN-001 — Closed for annual adapter reconciliation

Step 1.5.3A adds a [yearly ledger](../validation/financial_reconciliation.md).
The adapter rejects unexplained 100-unit discrepancies before PySAM, as
well as separate settlements combined with nonzero native credit streams.
The annual, first-year and final-year settlement changes matched a single
discounted payment stream. The caller must identify credits already embedded
in supplied bill amounts. Raw PySAM outside this adapter has no such guard.

[Step 1.5.3A CI](https://github.com/aazizbau/BD-SolarPV/actions/runs/51562692133)
at `096802514794c846b8380eefbd8e2b656cf12cba` passed 17 jobs and 34
installations. Expanded jobs passed 547 tests each and core jobs passed
511 with 36 expected skips each. The three settlement sensitivities
matched analytical references within 6.5e-12.

## FIN-002 — Closed for USD-native Cashloan reporting

The [Step 1.5.3B run](https://github.com/aazizbau/BD-SolarPV/actions/runs/51566801972)
at `78fec0c0c000e681b50db44c51e45707842d9d82` passed all 17 jobs and
34 independent installations. Expanded jobs passed 613 tests, core jobs
passed 576 with 37 expected optional skips, and all 34 Dhaka summaries agreed.

Step 1.5.3B documents [financial units and price assumptions](../validation/financial_units.md).
Local PySAM 8.0.0 tests verified controlled monetary rescaling, defined
and undefined IRR and paybacks, and strict JSON serialization. The raw
adapter still emits native results. Callers remain responsible for input
currency, price provenance and rate selection. Bangladesh-specific fiscal
validation and integration into client displays remain outside this check.
