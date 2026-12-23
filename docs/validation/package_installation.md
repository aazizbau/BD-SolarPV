# Independent package installation checks

[PKG-002](../audits/01_codebase_audit.md) asks whether a consumer can run
the packaged application with only its declared requirements. Source-first
pytest and a development environment can hide missing files or dependencies.
Run [the verifier](../../scripts/verify_install.py) from a checkout with
one of the [matrix interpreters](python_compatibility.md), venv, ensurepip
and a build frontend. The examples use Python 3.12. The verifier itself uses
only the standard library. Building and installing normally need network
access to a package index. The simulation runs offline.

## What each run covers

| Profile | Requirement | Verification |
|---|---|---|
| `core` | Local artifact with base dependencies | Both Python packages and headless API/CLI without requesting extras |
| `all` | Same artifact with `[all]` | PySAM.Cashloan, PySide6.QtWidgets, shapely, geopandas, rasterio, pyproj, requests, xarray and pyarrow |
| `ui` | Artifact with `[ui]` | Offscreen desktop simulation and shutdown |
| `finance` | Artifact with `[finance]` | Cashloan reference NPV and invalid input lengths |
| `geo` | Artifact with `[geo]` | GIS imports and synthetic footprint selection |
| `weather` | Artifact with `[weather]` | Offline weather data and Parquet round-trip |

See [individual-extra verification](optional_dependencies.md) for commands and evidence.

For [minimum core verification](minimum_dependencies.md), append
`--constraints constraints/min-core-py312.txt` to the core command.
The verifier resolves the path before changing directories and supplies it
to pip for each installation. It lists the resolved versions and checks
each pin against installed distribution metadata. Use one unconditional
`name==version` per line with optional comments. Missing distributions,
mismatched version strings and unsupported pin syntax fail verification.
Without this option the verifier keeps its normal resolver-selected behaviour.

The wheel tests the packaged files directly. For the source archive pip
resolves build requirements and builds an installable wheel. Each source
archive gets a unique temporary file URL so pip cannot reuse a wheel built
in a different run. Its recorded digest must match the original. Each gets a
separate temporary venv without system site packages. No development
installation or prior artifact installation is reused. pip may reuse
downloaded dependencies. The verifier clears inherited Python path settings,
runs the probe in isolated mode, uses absolute executable paths and sets
Qt to offscreen. It copies the probe and two Dhaka inputs outside the
checkout. Geo adds the synthetic footprints and sdist runs copy the source
archive. Temporary environments are removed on completion or failure.

The verifier checks pip's recorded local archive path and SHA-256,
`pip check`, distribution name, project and runtime versions, module
locations, schema, console entry point, help and CLI version. It compares
offline API and CLI results, reads both sets of summary and provenance
JSON and interval CSV exports, and checks the synthetic-data warning.

## Run locally

Use a new output directory or one containing exactly one wheel and one
source archive. The default is `dist`. Run from the repository root.

### Windows PowerShell

```powershell
py -3.12 -m pip install build
py -3.12 -m build
py -3.12 scripts/verify_install.py --profile core
py -3.12 scripts/verify_install.py --profile all
```

### Linux

Use a Python 3.12 build environment. On Ubuntu install `python3-venv` if
needed and `libegl1` for the expanded Qt check.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install build
python -m build
python scripts/verify_install.py --profile core
python scripts/verify_install.py --profile all
```

## Expected results

Each command prints two PASS lines with platform, profile and filename,
and returns zero. A failure identifies the artifact and command or check,
still attempts the other artifact and returns a nonzero status.
The synthetic example should produce 6.349994912917744 kWh AC over two
hours, 3.5 kWh consumption and three PASS irradiance records. Numerical
comparisons use relative tolerance 1e-10 and absolute tolerance 1e-9 in
the reported units. These allow small platform and serialization differences.
Synthetic example. Do not use as measured weather.

## Troubleshooting and limits

- For ambiguous or stale archives, build with `python -m build --outdir dist/fresh`
  and add `--dist-dir dist/fresh` to each verifier command.
- For missing pip, check that the selected interpreter can create a venv
  with ensurepip. For access failures verify that the same account can
  read the archives and write to an external temporary directory.
- For resolution failures inspect the first pip error, index connectivity,
  Python version and available platform wheels. The verifier disables pip
  configuration files. Use approved index environment variables if needed.
- For Qt import failures check the OS runtime libraries. Offscreen mode
  still requires the Qt shared libraries.
- A passing run covers the resolved versions on that interpreter and OS.
  PKG-002 remains open for other supported Python minors, optional minimum
  versions and additional dependency combinations. Imports do not exercise
  full optional workflows. The fixture checks regression consistency only.
  These checks do not publish artifacts.
