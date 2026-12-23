# Independent optional dependency checks

Step 1.4.3A checks whether each primary application extra supplies enough
dependencies to run its feature alongside the offline core. The verifier
installs the local wheel and source archive separately, each in a fresh
virtual environment. It requests just the selected extra and lets pip
resolve transitive dependencies. A module shared by several dependency
trees may legitimately be present.

## Profiles

| Profile | Direct optional requirements | Installed capability checked |
|---|---|---|
| `core` | None | Headless Python API and CLI |
| `ui` | PySide6-Essentials | Offscreen desktop workflow using PySide6.QtWidgets |
| `finance` | NREL-PySAM | Representative-year PySAM.Cashloan adapter |
| `geo` | Shapely, GeoPandas, Rasterio, pyproj | Local WGS84 footprint queries |
| `weather` | requests, xarray, pyarrow | Offline CSV ingestion and data round-trip |
| `all` | The four primary extras together | Core checks and imports of all nine optional modules |

The `dev` extra supplies tooling. Legacy and course-related groups
`course`, `storage`, `gis` and `analysis` are separate installation choices.
They are outside this matrix, including when some dependencies overlap.

## Functional checks

Every profile runs the [installation checks](package_installation.md).
The installed API simulates the copied synthetic Dhaka CSV before the
probe explicitly imports optional modules. A separate CLI process repeats
the scenario. Both must preserve the warning, exports and numerical baseline.

- **UI** constructs the window, waits up to 30 seconds for the worker,
  processes Qt events, compares the full summary with the API, checks that
  export is enabled and requires the window to close.
- **Finance** uses the PySAM 8 residential defaults and the same assumptions
  as `tests/test_optional.py`. The 8,760-sample case must give NPV
  −20,210.2844 within 0.1 absolute. The adapter must reject 8,759 and
  8,784 samples. This checks the adapter with synthetic data only.
- **Geo** checks the copied synthetic polygons at latitude 23.8103.
  Longitudes 90.4124, 90.4125 and 90.4126 select A, both and B respectively.
  The point (23, 90) must return no candidates. Shapely performs selection.
  The other three GIS imports check native dependency loading.
- **Weather** writes the three radiation components, ambient temperature
  and wind speed from the simulation intervals to temporary Parquet via
  PyArrow. Xarray compares the restored and original datasets. Requests
  is imported without contacting a provider.

## Run locally

Use a Python 3.12 environment with `build` installed. Start at the repository
root and use an output directory with one wheel and one source archive.
Installation normally needs package index access. The scenarios run offline.

### Windows PowerShell

```powershell
python -m build
if ($LASTEXITCODE) { throw "Build failed" }
foreach ($extra in 'ui','finance','geo','weather') {
    python scripts/verify_install.py --profile $extra
    if ($LASTEXITCODE) { throw "Verification failed for $extra" }
}
```

### Linux

Ubuntu UI verification needs `libegl1`. The verifier sets Qt to offscreen.

```sh
python -m build || exit 1
for extra in ui finance geo weather; do
    python scripts/verify_install.py --profile "$extra" || exit 1
done
```

## Evidence and limitations

Local verification on Windows x86-64 with CPython 3.12.16 and
`bd-solarpv` 0.3.0.dev0 passed all eight clean installations.

| Individual profile | Wheel | Source archive |
|---|---|---|
| ui | PASS | PASS |
| finance | PASS | PASS |
| geo | PASS | PASS |
| weather | PASS | PASS |

The [Step 1.4.2 evidence](python_compatibility.md) covers core and combined
extras. [Step 1.4.3A run 51056474367](https://github.com/aazizbau/BD-SolarPV/actions/runs/51056474367)
at `a3ed2f1491f605876981d0983e6c85bb2eef0685` passed all 16 jobs and
32 clean installations. All four individual profiles passed on Ubuntu
Python 3.12 with both artifact types. These jobs used resolver-selected
dependencies. The [minimum core check](minimum_dependencies.md) is separate.

The checks do not establish interactive display behaviour, live provider
compatibility, GIS processing beyond selection, or financial validity for
real projects. [PKG-002](../audits/README.md) remains open for minimum
versions, additional platforms and interpreter combinations for individual
extras, and other supported dependency combinations.
