# Contributing

## Choose a branch and describe the change

Keep `main` usable. Maintainers can continue small changes directly.
For substantial work use a short-lived branch and a reviewed pull request.
Use `feature/weather-cache`, `fix/weather-header`, `test/inverter-clipping`,
`docs/solar-inputs` or `release/0.3.0` as naming examples.

Use a descriptive commit prefix and an imperative summary.

```text
feat: add weather cache lookup
fix: reject corrupted weather records
test: check inverter clipping independently
docs: explain irradiation units
refactor: isolate weather parsing
perf: reuse shared interval boundaries
ci: install EGL for Ubuntu desktop tests
build: include the scenario schema in wheels
chore: refresh citation metadata
```

## Verify locally

Use a fresh Python 3.12 virtual environment at the GitHub checkout root.
See the [setup instructions](README.md). Use an empty build output directory
so each check sees one wheel and one source archive.

```sh
python -m pip install -e ".[dev]"
python -m pytest -q tests/test_version_consistency.py tests/test_pv_physics.py
python -m pytest -q -rs
bdsolar run examples/dhaka.json --offline
python -m build
python scripts/verify_docs.py
python scripts/verify_install.py --profile core
```

The documentation check runs offline against the checkout and temporary
extractions. The installation check creates fresh environments and may
download dependencies. Keep local scientific guides in MANIFEST.in and use
portable GitHub links in the metadata README. Review the
[distribution comparison](docs/validation/documentation_consistency.md).

For expanded coverage install `python -m pip install -e ".[dev,geo,finance,ui,weather]"`
and rerun the suite with `QT_QPA_PLATFORM=offscreen`. Report skipped tests.
Justify dependency changes in `pyproject.toml`, keep optional dependencies
in their extras and check the core install. Keep calculations independent
of network providers and UI imports.

Use synthetic, deterministic fixtures. Document units, time zones, interval
semantics and assumptions. For scientific changes derive expected values
independently, specify absolute and relative tolerances with justification
and explain any change to the [physical benchmarks](docs/validation/pv_physics.md)
or Dhaka baseline. Investigate discrepancies before updating expectations.
Record provider, edition, licence, attribution and checksum for external data
as described in [DATASETS.md](DATASETS.md). Verify redistribution rights.

## Submit for review

Link the issue or audit finding, describe scope, API and numerical impact,
include reproduction commands and test outcomes, and flag limitations.
Update documentation and the unreleased changelog. Wait for applicable CI
and review before merging substantial work.

Coordinate version changes with the maintainer. Start in `pyproject.toml`,
then align the source fallback, citation, README and changelog using the
[versioning policy and release checklist](docs/development/versioning.md).
GitHub hosts development through 0.9.x. Defer TestPyPI until final stable
preparation with explicit approval. Public PyPI requires separate approval
for stable 1.0.0 or later.

## Contribution terms

Follow the [approved scope](LICENSING.md) of 26 December 2026. Submit original
code, scripts, tests and notebook code under BSD-3-Clause and prose and
notebook narrative under CC-BY-4.0. Identify original synthetic fixtures for
explicit CC0-1.0 registration. Research datasets require separate approval.
Confirm authority to contribute and disclose third-party sources, permissions
and notices. No copyright assignment or contributor agreement is required.

Before release check the PyPI name, both archives, third-party rights and
dataset attribution. A TestPyPI rehearsal requires a configured trusted publisher
and an approved GitHub environment. Never commit API credentials or site exports.
