# Minimum core dependencies on Python 3.12

The [constraints file](../../constraints/min-core-py312.txt) exercises a
single combination of older core packages. It is separate from the
production requirements in [pyproject.toml](../../pyproject.toml).
The minimum job installs the development tools alongside the constrained
project, runs pytest, then checks both artifacts in separate core environments.
Build isolation and unpinned transitive dependencies retain normal resolution.

| Distribution | Declared requirement | Python 3.12 test pin |
|---|---|---|
| numpy | >=1.26 | 1.26.0 |
| scipy | >=1.12 | 1.12.0 |
| pandas | >=2.2 | 2.2.0 |
| pvlib | >=0.12 | 0.12.0 |
| PyYAML | >=6 | 6.0.1 |
| jsonschema | >=4.20 | 4.20.0 |
| tzdata | No lower bound | Resolver-selected |

The six pins have CPython 3.12 or universal wheels for Windows AMD64 and
Linux x86-64. [PyYAML 6.0](https://pypi.org/project/PyYAML/6.0/#files)
lacks matching wheels on these targets, so the test uses
[6.0.1](https://pypi.org/project/PyYAML/6.0.1/#files). This leaves builds
from the 6.0 source archive unverified. The other five pins match their
declared floors. A constraint limits resolution only when a requirement
is installed. The verifier checks each pin independently using installed
metadata and fails on a missing distribution or version mismatch.

## Local results

On Windows x86-64 with CPython 3.12.16, bd-solarpv 0.3.0.dev0 resolved
all six pins exactly and selected tzdata 2026.6. The isolated development
install passed `pip check`. Of 354 tests, 351 passed and three skipped
because Shapely, PySAM and PySide6 were absent from the core profile.
Pandas 2.2.0 emitted one deprecation warning about absent PyArrow.
It did not require PyArrow for these core operations.

The local wheel and source archive each passed in a fresh core environment.
Both passed `pip check`, confirmed all six pins with `importlib.metadata`
and reproduced 6.349994912917744 kWh over two hours with all three
irradiance records classified PASS through the offline API and CLI.

The first run hit 217 fixture setup errors because Windows denied access
to the shared pytest temporary directory. An unused per-run base directory
and disabled pytest cache resolved the permissions problem. No tests or
tolerances changed. The passing tests cover timestamp parsing, interval
precision, numeric validation, JSON schema handling, solar position,
irradiance and PVWatts. No production dependency adjustment was needed.

The local resolution also included the following packages. This snapshot
records the particular run without imposing additional constraints.

| Environment | Additional resolved versions |
|---|---|
| Core | pip 26.3.1, attrs 26.1.0, certifi 2026.11.20, charset-normalizer 3.5.3, h5py 3.16.0, idna 3.22, jsonschema-specifications 2025.9.1, python-dateutil 4.0.0, pytz 2026.6, referencing 0.37.0, requests 2.34.2, rpds-py 2026.9.1, typing_extensions 4.16.0, urllib3 2.8.1 |
| Development only | build 1.6.1, colorama 0.4.6, iniconfig 2.3.1, packaging 26.4, pluggy 1.7.0, Pygments 2.21.0, pyproject_hooks 1.3.3, pytest 9.2.0, setuptools 84.2.1, wheel 0.48.0 |

## Reproduce in a disposable environment

Run from the repository root with CPython 3.12 available. Stop at the
first failed command and keep the logs. The commands create a new directory
under the OS temporary folder. Remove that directory after inspection.

### Windows PowerShell

```powershell
$work = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
py -3.12 -m venv "$work/env"
$python = "$work/env/Scripts/python.exe"
$pins = "constraints/min-core-py312.txt"
& $python -m pip install -c $pins ".[dev]"
& $python -m pip check
& $python -m pip list --format=freeze
& $python -m pytest -q -rs -p no:cacheprovider --basetemp "$work/pytest"
& $python -m build --outdir "$work/dist"
& $python scripts/verify_install.py --profile core --dist-dir "$work/dist" --constraints $pins
```

### Linux

```sh
work=$(mktemp -d)
python3.12 -m venv "$work/env"
python="$work/env/bin/python"
pins=constraints/min-core-py312.txt
"$python" -m pip install -c "$pins" ".[dev]"
"$python" -m pip check
"$python" -m pip list --format=freeze
"$python" -m pytest -q -rs
"$python" -m build --outdir "$work/dist"
"$python" scripts/verify_install.py --profile core --dist-dir "$work/dist" --constraints "$pins"
```

## Coverage limits

[Step 1.4.3B run 51319554260](https://github.com/aazizbau/BD-SolarPV/actions/runs/51319554260)
at `eb92d2884453c33fcea3bda59eb931d751c87242` passed all 17 jobs and
34 clean installations, including the Ubuntu 3.12 minimum job. All six
pins were verified and all 34 Dhaka summaries were identical.
[PKG-002](../audits/README.md)
remains open. This check does not establish compatibility with arbitrary
transitive versions, later Python ABIs or the lowest supported versions of
Qt, PySAM, GIS and weather extras. Several extras have no explicit lower
bounds. The [individual checks](optional_dependencies.md) use normal
resolution. Test those floors separately before making support claims.
