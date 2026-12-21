# BD-SolarPV

A Python toolkit for rooftop photovoltaic screening in Bangladesh. A headless
Python API, command-line tool and optional Qt desktop client share a single pvlib
simulation. This is the **0.3.0.dev0 development preview**. Install from this
repository. There is no published release associated with this checkout.

[Roadmap](ROADMAP.md) · [Data notices](DATASETS.md) · [Contributing](CONTRIBUTING.md) · [Course notebooks](docs/course.md)

## Run the example

Use Python 3.12 in a fresh environment. Run from the repository root.

```sh
python -m venv .venv
# Linux or macOS
source .venv/bin/activate
python -m pip install .
bdsolar run examples/dhaka.json --offline --out outputs/dhaka
```

For a new Windows checkout, use PowerShell without changing execution policy.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\bdsolar.exe run examples/dhaka.json --out outputs/dhaka
```

In the original workspace, use `.course-env\Scripts\bdsolar.exe` directly.
Its Python 3.12 interpreter depends on the runtime in `.venv/runtimes`.
Keep both environments. The system Python 3.15 environment is separate.

## Reuse the engine

```python
from bdsolar import assess_site, simulate, rank_districts

site = assess_site(23.8103, 90.4125, data="examples/dhaka.json")
print(site.reference_yield, site.period_hours, site.warnings)

result = simulate("examples/dhaka.json", offline=True)
print(result.summary)
result.export("outputs/dhaka")

scores = rank_districts("examples/districts.csv", metric="reference_yield")
print(scores)
```

The synthetic example covers **two hours**. A 5 kWp array produces about
6.35 kWh of AC energy. Its illustrative bill difference is about 40.04 BDT.
There is no annual extrapolation. Export writes `summary.json`, `intervals.csv`
and `provenance.json` into the target folder, replacing files of those names.
Exports can contain private inputs. Keep them outside public repositories.

```sh
bdsolar site --lat 23.8103 --lon 90.4125 --data examples/dhaka.json
bdsolar cache examples/dhaka.json --out outputs/cache
bdsolar sweep examples/dhaka.json --tilts 10 23 35
bdsolar district rank examples/districts.csv --metric reference-yield --format csv
python examples/client.py
```

The cache command prints the path to a portable JSON scenario. Keep it with
its adjacent CSV. Running this snapshot verifies the weather checksum and
requires no original source file. Treat the cache as private.

Analysis commands write JSON to stdout by default. Input errors use exit code
2 and missing optional dependencies use 3. Diagnostics go to stderr.

## Optional features

| Install from checkout | Use |
| --- | --- |
| `python -m pip install ".[ui]"` | Run `bdsolar ui`, open `examples/dhaka.json`, inspect and export the result |
| `python -m pip install ".[geo]"` | Add `--footprints examples/roofs.geojson` to the site command |
| `python -m pip install ".[finance]"` | Call `bdsolar.finance.cashloan` with a fully specified PySAM model |
| `python -m pip install ".[all]"` | Desktop, GIS, finance and weather dependencies |
| `python -m pip install -e ".[course,dev]"` | Course notebooks, Streamlit, tests and build tools |

The sample point lies on two synthetic roof boundaries. Both IDs are returned.
A missing inventory, a point outside every polygon and an ambiguous match
have distinct warnings. No building is selected automatically. Without local
weather, yield is unavailable. Supplied coordinates must match the scenario.
Reference yield uses 1 kWp, 23° tilt, south, DC/AC 1.2 and 14% losses over
the supplied period. It excludes near shading.

## Input contract and assumptions

Start from [the scenario](examples/dhaka.json) and [schema v1](src/bdsolar/scenario.schema.json).
The weather file path is relative to the scenario. Use a local CSV with
explicit start and end timestamps including UTC offsets. Intervals must be
ordered, contiguous and positive. Use mean GHI, DNI and DHI in W/m²,
air temperature in °C, wind speed in m/s and optional interval load in kWh.
Include a dataset identifier, weather kind and, where available, retrieval
time and SHA-256. The reader converts timestamps to UTC, preserves leap days
and rejects missing samples. Exported input hashes cover the original CSV bytes.

Supply ambient air temperature in `temp_air` as degrees Celsius. The provisional
software limits are **−90 °C to 60 °C inclusive**. Decode provider-specific
missing-value markers before ingestion and convert Kelvin to Celsius yourself.
The reader rejects the entire input at the first missing, non-numeric, boolean,
non-finite or out-of-range temperature. The error identifies the data record
starting at 1 after the header. The reader never converts Kelvin, fills gaps,
interpolates, clips temperatures or drops invalid records.

The model uses midpoint solar position, isotropic sky, albedo 0.2, Faiman
temperature, PVWatts DC with −0.004/K, explicit fractional losses and a
96% nominal inverter. Check the per-interval night and irradiance closure
diagnostics. Large intervals across sunrise and sunset reduce accuracy.

Optional flat import and export rates represent a user-defined scenario.
They exclude Bangladesh tariff rules, demand charges, taxes and credit carry.
Omit rates to leave billing unavailable. The optional Cashloan adapter accepts
8,760 hourly kW values, explicit model inputs and one reconciled benefit per
analysis year. See [the integration test](tests/test_optional.py). The adapter
does not infer financial parameters from a two-hour simulation.

District ranking accepts pre-aggregated observations for one year and scenario.
Columns are district, year, scenario, coverage (0–1) and a metric such as
reference_yield (annual kWh/kWp). Coverage below 90% is excluded by default.
Ties use average rank. A single eligible district receives no relative score.
The example contains invented identifiers. National coverage, automated
weather retrieval, canopy shading, engineering design and verified billing
remain on the [roadmap](ROADMAP.md). Field validation is pending.

## Existing course users

The original `bdsolarpv` import and `python -m streamlit run app/Home.py`
remain available. Use `python -m jupyterlab` for the course.
To convert the original YAML, call `bdsolar.schemas.migrate_course` with the
YAML path, a weather dictionary, `loss_fraction` and `dc_ac_ratio`, then save
the returned dictionary as JSON next to the weather file. The original fixed
performance ratio is omitted to avoid double-counting losses. No other
historical format has been verified.

## Release status

See [CHANGELOG.md](CHANGELOG.md). The repository includes packaging tests
and a manual TestPyPI workflow. Code licensing and publication require
maintainer review. The supplied roadmap is a proposal based on a different
baseline. This README describes the implemented interfaces.
