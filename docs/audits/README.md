# Audit follow-up

The [original audit](01_codebase_audit.md) records findings at its reviewed
revision. Follow-up evidence belongs here without changing that report.

## PKG-001 — Open, release blocker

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

The Windows NREL-PySAM 8.0.0 installation contains
`PySAM/defaults/cashloan_pvwattsresidential.df` with SHA-256
`f95717ba4ac603e2f92965ac9e0762182f8b2b8550f490fb3168ae3b92525971`.
This identifies the local comparison preset. Its file is absent from the
BD-SolarPV archives. Review the [fixture comparison](../validation/financial_regression.md)
against the corresponding SAM release before relying on the
[upstream development licence](https://github.com/NatLabRockies/SAM/blob/develop/LICENSE).

The original missing-licence defect is corrected. Keep PKG-001 open for
the source archive's residential fixture. The [PySAM notice](../../THIRD_PARTY_NOTICES.md)
is included, but the provenance and any additional redistribution terms
for the underlying SAM defaults still need confirmation. Record evidence
or replace affected inputs with independently sourced values before closure.
Review other external contributions and future bundles per the
[release checklist](../licensing/release_checklist.md).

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
