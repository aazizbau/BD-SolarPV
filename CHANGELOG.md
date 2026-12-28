# Changelog

## 0.3.0.dev0 (unreleased)

### Fixed

- Reject verified snapshot objects in Python `sweep()` and `assess_site()`
  before deriving a different system (R12-01). Use a separate editable
  project for those calculations. Verified replay is unchanged.

- Reject unrepresentable PV capacity, DC/AC ratio, rated power and
  inverter limits before simulation. Report invalid power and interval
  energy calculations instead of misleading results (E-03).

- Validate interval power, energy balances, self-consumption-first grid
  flows and specific yield before publishing results and when verifying
  existing exports. Inconsistent edits now raise a validation error.

- Reject duplicate scenario keys before simulation and cache creation.
  YAML now requires string mapping keys and rejects merges and collection
  aliases. Review any earlier ambiguous originals before reusing snapshots.

- Stage and verify result exports, protect known scenario and weather
  inputs, restore previous files after handled replacement failures and
  add a completion manifest (ARCH-003, result export only).

- Validate WGS84 building identifiers, coordinates, rings and topology
  before returning candidates. Report footprint input and dependency
  errors separately in the site CLI (GIS-002 and part of ARCH-002).

- Follow up Step 1.7A by rejecting ambiguous district headers, malformed
  CSV records and NULs, and comparing decimal coverage before rounding
  (Step 1.7A.1).

- Validate district identity, calendar year or TMY, scenario, coverage
  and physical metrics before scoring CSV or DataFrame inputs (GIS-001).

- SCI-001 (a283224) rejects invalid ambient temperatures before simulation.
- SCI-002 validates weather CSV headers and record structure before parsing
  (611818f) and rejects embedded NUL bytes (d5fe916).
- SCI-003 (8f7e5a2) checks interval durations and continuity and flags
  intervals crossing the modelled solar horizon.
- SCI-004 (f003af1) screens irradiance consistency with warnings and optional strict rejection.
- ARCH-001 (3e82a8f) isolates simulation inputs and provenance from mutable references.

### Added

- Check documentation links in extracted packages and standalone metadata.
  Include scientific validation guides in the source archive and document
  checkout-only resources, portable installation and private snapshot transfer.

- Stage and verify cache writes before publication. Use `load_snapshot()`
  or `bdsolar run ... --snapshot` to check both file hashes and record
  the verified scenario identity during offline replay.

- Record the 26 December 2026 licensing decision, component notices,
  synthetic dataset register and archive verification.

- Introduce the bd-solarpv distribution, bdsolar API and CLI, and optional Qt client.
- Add offline interval PV screening, energy balance and example flat rates.
- Add local footprint matching, pre-aggregated district ranking and a low-level Cashloan adapter.

### Changed

- Restructure the course scaffold as an installable package with optional dependencies (dcca1ab).
- Preserve bdsolarpv imports and the Streamlit course app from 0.1.0.dev0.

There is no 0.2 input format in this checkout. Only the supplied course YAML has a migration helper.

### Testing

- Run Windows and Ubuntu GitHub Actions for core and expanded dependencies,
  including wheel and sdist checks (dcca1ab). Install EGL for Ubuntu Qt tests (3b7f21d).
- TEST-001 (9321ad8) adds independent physical benchmarks from irradiance
  transposition through AC energy integration.
- Check source version consistency across packaging, citation and documentation.

### Documentation

- Record the [independent codebase audit](docs/audits/01_codebase_audit.md) (dfee4fa).
- Document [GitHub milestones and publication approvals](docs/development/versioning.md).
