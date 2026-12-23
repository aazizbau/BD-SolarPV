# Python compatibility

The [package workflow](../../.github/workflows/tests.yml) targets regular
64-bit CPython. The package still declares Python >=3.12. The matrix
samples that range and makes no claim about later minors or free-threaded builds.

| Runner | Python | Development profiles | Step 1.4.2 CI evidence |
|---|---|---|---|
| ubuntu-latest | 3.12 | core, expanded | Both passed |
| ubuntu-latest | 3.13 | core, expanded | Both passed |
| ubuntu-latest | 3.14 | core, expanded | Both passed |
| windows-latest | 3.12 | core, expanded | Both passed |
| windows-latest | 3.13 | core, expanded | Both passed |
| windows-latest | 3.14 | core, expanded | Both passed |

Each row represents two independent jobs. Core installs `.[dev]` and
verifies the base artifacts. Expanded installs `.[dev,geo,finance,ui,weather]`
and verifies the artifacts with `[all]`. Each job runs pytest with skip
reasons, builds both distributions and invokes the
[clean installation verifier](package_installation.md).

[Step 1.4.2 run 51052844446](https://github.com/aazizbau/BD-SolarPV/actions/runs/51052844446)
passed all 12 jobs and 24 clean installations at commit
`a9c707bce25f8c54897903f1816ff36b50e4ea05`. Each of the six core jobs
passed 351 tests with three expected skips for footprint selection, desktop
and Cashloan. Each of the six expanded jobs passed 354 tests.
The four [individual-extra jobs](optional_dependencies.md) passed alongside
this matrix in [Step 1.4.3A run 51056474367](https://github.com/aazizbau/BD-SolarPV/actions/runs/51056474367)
at `a3ed2f1491f605876981d0983e6c85bb2eef0685` (16 jobs, 32 clean installs).
Step 1.4.3B added a separate [minimum core job](minimum_dependencies.md)
on Ubuntu Python 3.12. [Run 51319554260](https://github.com/aazizbau/BD-SolarPV/actions/runs/51319554260)
passed all 17 jobs and 34 artifact checks at commit
`eb92d2884453c33fcea3bda59eb931d751c87242`. All six minimum pins were
verified and the 34 Dhaka summaries matched.

## Evidence and limits

On Windows CPython 3.12.16 the existing development environment passed
354 tests with no skips. It lacked GeoPandas, Rasterio, pyproj and xarray.
Step 1.4.1 separately verified both profiles and both artifacts on that
interpreter. Python
3.13 and 3.14 were unavailable locally.

An additional Windows 3.15.3 environment failed collection in pvlib 0.8.1
because it uses `np.Inf`, removed in NumPy 2.0. It had NumPy 2.5.5 and
violated the project's pvlib >=0.12 requirement. This leaves 3.15 support
undetermined.

The following [PyPI metadata](https://pypi.org/) snapshot checked
non-yanked wheel tags, project constraints and Python version ranges for
the six Windows AMD64 and Linux x86-64 targets. Each listed release offered
a matching wheel for each target. Versions here are observations, not pins.

| Group | Direct dependencies inspected |
|---|---|
| Core | NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, pvlib 0.16.2, tzdata 2026.6, PyYAML 6.0.5, jsonschema 4.26.0 |
| Development | pytest 9.2.0, build 1.6.1, wheel 0.48.0, setuptools 84.2.1 |
| Finance and GUI | NREL-PySAM 8.0.0, PySide6-Essentials 6.12.1 |
| GIS | Shapely 2.2.0, GeoPandas 1.2.1, Rasterio 1.5.2, pyproj 3.8.0 |
| Weather | requests 2.34.2, xarray 2026.12.0, pyarrow 27.0.0 |

Tags alone cannot confirm dependency resolution, native library loading
or runtime behaviour. Minimum versions, individual extras, course and
analysis tooling remain outside this 12-job matrix. See [PKG-002](../audits/README.md).

## Reproduce one job

Start at the repository root. Choose a fresh directory per run. Substitute
3.13 or 3.14 as needed. For expanded checks set the extras to
`dev,geo,finance,ui,weather` and profile to `all` together.

### Windows PowerShell

```powershell
$minor = "3.12"
$extras = "dev"
$profileName = "core"
$env:QT_QPA_PLATFORM = "offscreen"
$work = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
py "-$minor" -m venv "$work/env"
$python = "$work/env/Scripts/python.exe"
& $python -VV
& $python -m pip --version
& $python -m pip install ".[$extras]"
& $python -m pip list --format=freeze
& $python -m pytest -q -rs
& $python -m build --outdir "$work/dist"
& $python scripts/verify_install.py --profile $profileName --dist-dir "$work/dist"
```

### Ubuntu or Linux

Install the selected interpreter's venv support. Ubuntu expanded jobs
also install `libegl1` for Qt, even in offscreen mode.

```sh
minor=3.12
extras=dev
profile=core
export QT_QPA_PLATFORM=offscreen
work=$(mktemp -d)
"python$minor" -m venv "$work/env"
python="$work/env/bin/python"
"$python" -VV
"$python" -m pip --version
"$python" -m pip install ".[$extras]"
"$python" -m pip list --format=freeze
"$python" -m pytest -q -rs
"$python" -m build --outdir "$work/dist"
"$python" scripts/verify_install.py --profile "$profile" --dist-dir "$work/dist"
```

## Interpret a failure

- Compare the exact interpreter, pip and dependency versions with a passing
  job for the same commit. Check the first failing step and traceback.
- For missing distributions check Python requirements, platform and ABI
  tags with `python -m pip debug --verbose`. Compiled wheels may require
  a matching CPython minor or support several minors via the stable ABI.
- For a DLL or shared object error check native runtimes, Qt EGL and GIS
  libraries. For a removed symbol check the importing package and its
  dependency versions before attributing the failure to Python.
- Core jobs can skip optional GIS, Qt and PySAM tests. Investigate those
  skips in expanded jobs. The all-profile import checks are mandatory.
- Compare wheel and source PASS lines separately. A source-only failure
  can indicate missing build inputs. Investigate numerical differences
  against the [physical benchmarks](pv_physics.md) at existing tolerances.
