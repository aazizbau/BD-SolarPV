# BD-SolarPV

A Python toolkit for rooftop photovoltaic screening in Bangladesh. A headless
Python API, command-line tool and optional Qt desktop client share a single pvlib
simulation. The 0.3.0 Scientific Engineering Baseline is being prepared
for GitHub. Final verification and maintainer approval are pending.

**Current version:** `0.3.0`

[Roadmap](https://github.com/aazizbau/BD-SolarPV/blob/main/ROADMAP.md) · [Data notices](https://github.com/aazizbau/BD-SolarPV/blob/main/DATASETS.md) · [Contributing](https://github.com/aazizbau/BD-SolarPV/blob/main/CONTRIBUTING.md) · [Course notebooks](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/course.md)

## Development status and Python support

**Unreleased.** Use reviewed local inputs for preliminary screening and
supervise course exercises. The synthetic examples establish regression
consistency. Field accuracy and Bangladesh tariff compliance remain
unverified. Public PyPI publication has **not been approved**.

The package requires Python 3.12 or later. The [compatibility matrix](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/python_compatibility.md)
covers CPython 3.12, 3.13 and 3.14 on Windows and Ubuntu. Use 3.12 for
these instructions. Later interpreters and other platforms are unverified.
WSL users can follow the Linux commands.

## Install from a GitHub checkout

Cloning selects the default branch, which can contain a different version.
For 0.3.0 verification, use the designated preparation checkout. Record
`git rev-parse HEAD` and confirm a clean working tree before collecting
final evidence. The clone commands below are for a new checkout.

```sh
git clone https://github.com/aazizbau/BD-SolarPV.git
cd BD-SolarPV
```

Create a new environment in an unused location. On Windows PowerShell run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On Linux or WSL run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

From the checkout root in the active environment run

```sh
python -m pip install .
bdsolar --version
bdsolar run examples/dhaka.json --offline --out outputs/dhaka
```

If PowerShell blocks activation, use `.venv\Scripts\python.exe` and
`.venv\Scripts\bdsolar.exe` directly. Installation may download dependencies.
The example runs offline.

## Install a local wheel or source archive

To build both files from source, run `python -m pip install build` and
`python -m build` in the checkout. In a fresh environment choose **one**
command below, adjusting the file path to your local artifact.

```sh
python -m pip install "dist/bd_solarpv-0.3.0-py3-none-any.whl"
python -m pip install "dist/bd_solarpv-0.3.0.tar.gz"
```

Both install `bdsolar`, the CLI, the educational `bdsolarpv` modules and
component licences and notices. For the examples below, work from a
checkout or an **extracted** source archive with its `examples/` directory.
Installing either artifact alone leaves out those files, tests, citation
file and scientific guides. Notebooks, the original Streamlit app and
developer scripts require the checkout. [Compare distributions](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/documentation_consistency.md).

## Python API and safe result exports

```python
from bdsolar import assess_site, simulate, rank_districts
from bdsolar.exports import verify_export

site = assess_site(23.8103, 90.4125, data="examples/dhaka.json")
print(site.reference_yield, site.period_hours, site.warnings)

result = simulate("examples/dhaka.json", offline=True)
print(result.summary)
result.export("outputs/dhaka")
verify_export("outputs/dhaka")

scores = rank_districts("examples/districts.csv", metric="reference_yield")
print(scores)
```

The synthetic example covers **two hours**. A 5 kWp array produces about
6.35 kWh of AC energy. Its illustrative bill difference is about 40.04 BDT.
There is no annual extrapolation. Export stages `summary.json`, `intervals.csv`
and `provenance.json`, then publishes `export-manifest.json` last. Use
`bdsolar.exports.verify_export` to check file hashes, interval energy
(`ac_w * hours / 1000`), totals and specific yield. With load data,
the current no-storage model requires self-consumption first and
conservation of generation and demand in every interval. Consistency
checks cannot establish measured field performance.
Use one writer per folder. Replacement of the set is not atomic. Keep
private inputs and recovery files out of public repositories. See
[verification and recovery](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/safe_exports.md).

### Reuse an editable scenario

Use unique keys at every level in JSON, YAML and YML. Duplicate names
stop loading and caching even when the values agree. YAML accepts scalar
aliases and rejects merge keys and collection aliases. See
[scenario input integrity](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/scenario_input_integrity.md)
for examples and guidance on checking previously cached inputs.

Each simulation validates its own snapshot of the scenario inputs. You can
change a setting for the next run without changing an earlier result.

```python
from bdsolar import load_scenario, simulate

project = load_scenario("examples/dhaka.json")
small = simulate(project)
project.inputs["system"]["capacity_kwp"] = 10
large = simulate(project)

assert small.provenance["inputs"]["system"]["capacity_kwp"] == 5
assert large.provenance["inputs"]["system"]["capacity_kwp"] == 10
```

Provenance records the inputs used, weather file SHA-256, assumptions,
quality settings and a separate copy of the warnings. Keep the original
weather file or cache the scenario for replay. Returned results remain
editable. Later exports include edits that pass consistency checks.
Snapshot isolation provides no tamper protection.

## Command line and verified snapshot replay

Use `simulate(load_snapshot(path))` or `bdsolar run ... --snapshot` to
replay an unchanged verified pair. Python `sweep()` and `assess_site()`
reject verified Scenario objects. A tilt comparison or reference system
creates a new design outside the original snapshot's identity.

If you previously passed a verified object, first replay the original.
Copy its weather CSV into a new private directory and save the reviewed
inputs there as a new project JSON, retaining the CSV reference and hash.
For `assess_site()`, pass the new JSON or YAML file path (str or Path)
as `data`. For `sweep()`, use the path or an editable Scenario such as
`load_scenario(new_path)`.
Ordinary JSON and YAML paths remain editable, even with hash-shaped names.
Never edit the cached pair in place.

```sh
bdsolar site --lat 23.8103 --lon 90.4125 --data examples/dhaka.json
bdsolar cache examples/dhaka.json --out outputs/cache
bdsolar sweep examples/dhaka.json --tilts 10 23 35
bdsolar district rank examples/districts.csv --metric reference-yield --format csv
python examples/client.py
```

The cache command prints the path to a portable JSON scenario. Keep it with
its adjacent CSV. Use `bdsolar run <printed-path> --snapshot --offline`
or `simulate(load_snapshot(path))` after importing both functions from
`bdsolar`. This checks both filename hashes without the original files.
Plain runs treat the JSON as editable. Treat the cache as private.
See [snapshot integrity and recovery](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/cache_integrity.md)
for storage requirements and the editable-copy workflow.

```python
from bdsolar import cache_scenario, load_snapshot, simulate

path = cache_scenario("examples/dhaka.json", "outputs/cache")
result = simulate(load_snapshot(path))
assert result.provenance["snapshot_sha256"] == path.stem
```

### Paths, transfer and privacy

Editable projects resolve relative weather filenames beside the resolved
scenario file. Absolute weather paths are accepted and can appear in exported
inputs. Relative cache and export destinations start in the working directory.
Exports protect known scenario and weather files from replacement. Use separate
output folders. To transfer a run, copy the cached JSON and its adjacent
hash-named CSV together, then use `load_snapshot` or `--snapshot` at the new
location. The portable weather basename replaces the original path. Other
user metadata can still reveal local paths. Review coordinates, building IDs,
electricity use, tariff assumptions and filesystem details before sharing
inputs, caches, outputs or recovery files. Hashes check integrity without
authenticating the author.

Analysis commands write JSON to stdout by default. Input errors use exit code
2 and missing optional dependencies use 3. Diagnostics go to stderr.

## Desktop application and optional dependencies

| Install from checkout | Use |
| --- | --- |
| `python -m pip install ".[ui]"` | Run `bdsolar ui`, open `examples/dhaka.json`, inspect and export the result |
| `python -m pip install ".[geo]"` | Add `--footprints examples/roofs.geojson` to the site command |
| `python -m pip install ".[finance]"` | Call `bdsolar.finance.cashloan` with a fully specified PySAM model |
| `python -m pip install ".[weather]"` | Data processing libraries for offline workflows |
| `python -m pip install ".[all]"` | Desktop, GIS, finance and weather dependencies |
| `python -m pip install -e ".[course,dev]"` | Course notebooks, Streamlit, tests and build tools |

### Building footprint selection

After installing the geo extra, run

```sh
bdsolar site --lat 23.8103 --lon 90.4125 --data examples/dhaka.json --footprints examples/roofs.geojson
```

Supply a local WGS84 GeoJSON FeatureCollection with unique building IDs and
closed Polygon or MultiPolygon rings in longitude, latitude order.
See [building footprint validation](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/building_footprints.md)
for boundary, courtyard and error examples. A footprint alone cannot
establish usable roof area or installation suitability.

The sample point lies on two synthetic roof boundaries. Both IDs are returned.
A missing inventory, a point outside every polygon and an ambiguous match
have distinct warnings. No building is selected automatically. Without local
weather, yield is unavailable. Supplied coordinates must match the scenario.
Reference yield uses 1 kWp, 23° tilt, south, DC/AC 1.2 and 14% losses over
the supplied period. It excludes near shading.

## Weather CSV specification

Start from [the scenario](https://github.com/aazizbau/BD-SolarPV/blob/main/examples/dhaka.json) and [schema v1](https://github.com/aazizbau/BD-SolarPV/blob/main/src/bdsolar/scenario.schema.json).
Prefer a scenario-relative weather path. Supply a comma-separated
UTF-8 file with or without a BOM. Embedded NUL bytes (0x00) are prohibited
everywhere, including metadata. LF and CRLF are supported. Use the exact
lowercase names below in any order.

| Column | Required | Meaning and units |
| --- | --- | --- |
| `start`, `end` | Yes | ISO 8601 timestamps with an explicit offset such as `+06:00` or `Z` |
| `ghi` | Yes | Mean global horizontal irradiance (W/m²) |
| `dni` | Yes | Mean direct normal irradiance (W/m²) |
| `dhi` | Yes | Mean diffuse horizontal irradiance (W/m²) |
| `temp_air` | Yes | Ambient air temperature (°C) |
| `wind_speed` | Yes | Wind speed (m/s) |
| `load_kwh` | Only for billing with rates | Energy consumed during the interval (kWh) |

Column names must be nonempty, free of surrounding whitespace and unique
under Unicode case folding. Extra metadata columns follow the same rules.
Their values are ignored in calculations. Enclose fields containing commas,
double quotes or line breaks in double quotes. Double any embedded double quote.

Include at least one data record. Every logical record must have exactly as
many fields as the header, including placeholders for empty metadata. Blank
records and extra delimiters are invalid. A final newline is optional. An
empty measurement field fails numerical validation even when the width is correct.

Supply **interval-mean weather** for intervals longer than zero and at most
**60 minutes**. This upper limit is provisional. After converting both timestamps
to UTC, the reader checks elapsed time and requires each start to equal the
previous end. Durations may vary within a file. Gaps, duplicates, overlaps and
out-of-order records are rejected without resampling. Each interval's energy
uses its actual duration.

Daily averages cannot be used directly. A single solar position cannot
represent daylight and darkness over a whole day. For example, the midpoint
of a noon-to-noon interval is midnight, so the model would discard all
daylight generation. Supply hourly or finer weather from the source.

This synthetic example includes a quoted metadata field.

```csv
start,end,ghi,dni,dhi,temp_air,wind_speed,load_kwh,station
2026-03-21T11:00:00+06:00,2026-03-21T11:30:00+06:00,740,700,120,29,2,2,"Dhaka, BD"
2026-03-21T11:30:00+06:00,2026-03-21T12:00:00+06:00,810,750,125,30,2,0.5,"Dhaka, BD"
```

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

## Irradiance consistency screening

Set `irradiance_qc_mode` in the scenario's `weather` object. The Python API,
CLI and desktop client read the same schema version 1 setting. These two
examples show alternative weather sections for the supplied Dhaka project.

```json
{
  "weather": {
    "file": "demo.csv", "dataset": "demo-v1", "kind": "synthetic",
    "irradiance_qc_mode": "warn"
  }
}
```

```json
{
  "weather": {
    "file": "demo.csv", "dataset": "demo-v1", "kind": "synthetic",
    "irradiance_qc_mode": "strict"
  }
}
```

- **warn** is the default when the field is omitted. Generation uses the
  original measurements even for failed records. Review the counts before
  interpreting the energy total.
- **strict** rejects the first WARN or FAIL before plane-of-array irradiance
  or power is calculated. The error includes the one-based data record, UTC
  bounds, components, reason and applicable tolerance. The CLI returns exit
  code 2 with JSON on stderr and writes no results for the rejected run.
  NOT_EVALUATED alone does not prevent simulation.

### Calculation and thresholds

Let G, B and D denote interval-mean GHI, DNI and DHI in W/m². Let z be the
apparent solar zenith at the interval midpoint in degrees. The dimensionless
projection μ is zero at and below the modelled horizon.

```text
μ = max(0, cos(z × π / 180))
component_sum_w_m2 = D + B × μ
closure_error_w_m2 = G − component_sum_w_m2
closure_ratio = G / component_sum_w_m2
```

A positive residual means measured GHI exceeds the projected sum. The ratio
is dimensionless and blank when the denominator is zero. A numeric ratio
may be retained for diagnostics even when the interval is excluded from
classification by ratio. The independent absolute-error warning remains
active when any absolute residual exceeds 100 W/m² in a completed run.

For ordinary daylight without a horizon crossing, apply these inclusive
ratio bounds when the component sum is **greater than 50 W/m²**.

| Apparent zenith | Accepted ratio |
| --- | --- |
| Below 75° | 0.92 through 1.08 |
| 75° through less than 90° | 0.85 through 1.15 |

The screening uses a small floating-point allowance at the ratio and
component-sum boundaries. The following table gives the decision order.
See `irradiance_qc` and `irradiance_qc_reason` in `intervals.csv`.

| Classification | Condition | Reason |
| --- | --- | --- |
| NOT_EVALUATED | Endpoints differ in daylight status | `horizon_crossing` |
| NOT_EVALUATED | Midpoint z ≥ 90° | `nighttime` |
| FAIL | G = 0 and either D > 0 or both B > 0 and μ > 0 | `zero_ghi_with_positive_components` |
| FAIL | G > 50 W/m² and component sum = 0 | `positive_ghi_without_components` |
| NOT_EVALUATED | Remaining component sums ≤ 50 W/m² | `low_irradiance` |
| WARN | Ratio outside the applicable bounds | `ratio_outside_tolerance` |
| PASS | Ratio within the applicable bounds | `consistent` |

The two FAIL rules are BD-SolarPV checks and take precedence over low signal.
The `irradiance_qc` summary counts records in each class. Its
`evaluated_fraction` is (passed + warned + failed) / total, so excluded
observations never increase the pass count. Provenance records the effective
mode, method, thresholds, reference and limitations.

### Scientific scope

The ratio bands adapt the global-to-summed-shortwave comparison in
[Long and Dutton, BSRN Global Network recommended QC tests, V2.0, page 3](https://bsrn.awi.de/fileadmin/user_upload/bsrn.awi.de/Publications/BSRN_recommended_QC_tests_V2.pdf).
The original comparison's upper zenith band extends beyond 90° to below
93°. Here the wider band begins at exactly 75°, night starts at 90°, and
exactly 50 W/m² is excluded from the ratio test. We also exclude horizon
crossings and add the contradiction rules above. Other BSRN tests, including
physically possible and extremely rare limits, are outside this screen.

Mean DNI multiplied by a midpoint projection can differ from the mean of
the instantaneous projected beam, especially with rapidly changing clouds
or low solar elevation. Review warnings against the source time convention
and instrument data. PASS indicates consistency under this screen only.
Synthetic examples exercise the software and establish neither full BSRN
compliance nor field accuracy.

## Model assumptions

See the [independent PV physics checks](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/pv_physics.md) for equations, benchmark results and tolerances.

The model uses midpoint solar position, isotropic sky, albedo 0.2, Faiman
temperature, PVWatts DC with −0.004/K, explicit fractional losses and a
96% nominal inverter. Check the per-interval night and irradiance closure
diagnostics.

The boolean `solar_horizon_crossing` in `intervals.csv` flags intervals whose
start and end differ in daylight status. The model uses pvlib apparent solar
zenith below 90° for daylight and 90° or above for night. The summary warns
how many intervals cross this modelled horizon. Local buildings, trees and
terrain are excluded.

The flag is diagnostic only. Power still uses the interval midpoint. An hourly
interval can include daylight with a nighttime midpoint, or darkness with a
daytime midpoint. This can bias estimates in either direction. Finer weather
data can better resolve sunrise and sunset.

Optional flat import and export rates represent a user-defined scenario.
They exclude Bangladesh tariff rules, demand charges, taxes and credit carry.
Omit rates to leave billing unavailable. The optional Cashloan adapter accepts
8,760 hourly kW values, explicit model inputs and one reconciled benefit per
analysis year. See [the integration test](https://github.com/aazizbau/BD-SolarPV/blob/main/tests/test_optional.py). The adapter
does not infer financial parameters from a two-hour simulation.

### District ranking

District ranking accepts pre-aggregated observations for one four-digit
year or `TMY` and one nonblank scenario. Use unique, unpadded district
codes or names, coverage (0–1) and a metric such as reference_yield
(annual kWh/kWp). Preserve leading zeros by loading codes as text.
Missing metrics and missing, zero or below-threshold coverage leave rows
unranked. The default threshold is 90%. Ties use average rank. Scores
compare eligible peers only and require at least two. See the
[district ranking rules and examples](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/district_ranking.md).
The example contains invented identifiers. National coverage, automated
weather retrieval, canopy shading, engineering design and verified billing
remain on the [roadmap](https://github.com/aazizbau/BD-SolarPV/blob/main/ROADMAP.md). Field validation is pending.

## Scientific validation and limitations

Independent [PV benchmarks](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/pv_physics.md) and
[energy and illustrative billing checks](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/energy_balance_billing.md)
test calculations on controlled inputs. The experimental [Cashloan integration](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/financial_regression.md)
uses a separate financial fixture. These checks do not establish performance
on measured rooftops. No automatic panel layout, detailed shading analysis,
certified engineering design or verified Bangladesh tariffs are provided.

## Educational resources (checkout only)

The original `bdsolarpv` import and `python -m streamlit run app/Home.py`
remain available. Use `python -m jupyterlab` for the course.
To convert the original YAML, call `bdsolar.schemas.migrate_course` with the
YAML path, a weather dictionary, `loss_fraction` and `dc_ac_ratio`, then save
the returned dictionary as JSON next to the weather file. The original fixed
performance ratio is omitted to avoid double-counting losses. No other
historical format has been verified.

## Contributions, citation and licensing

Follow the [contribution guide](https://github.com/aazizbau/BD-SolarPV/blob/main/CONTRIBUTING.md) for tests and review.
Cite the version used with [CITATION.cff](https://github.com/aazizbau/BD-SolarPV/blob/main/CITATION.cff) and record the
input hashes and dependency versions for reproducibility.

On 26 December 2026 MD ABDUL AZIZ BHUIYAN approved
[BSD-3-Clause for original software](https://github.com/aazizbau/BD-SolarPV/blob/main/LICENSE),
[CC BY 4.0 for original documentation](https://github.com/aazizbau/BD-SolarPV/blob/main/LICENSES/CC-BY-4.0.txt) and
[CC0](https://github.com/aazizbau/BD-SolarPV/blob/main/LICENSES/CC0-1.0.txt) exclusively for registered original synthetic
data. See [component scope](https://github.com/aazizbau/BD-SolarPV/blob/main/LICENSING.md), [third-party notices](https://github.com/aazizbau/BD-SolarPV/blob/main/THIRD_PARTY_NOTICES.md),
[citation metadata](https://github.com/aazizbau/BD-SolarPV/blob/main/CITATION.cff) and the [dataset register](https://github.com/aazizbau/BD-SolarPV/blob/main/DATASETS.md).
Research datasets require individual approval.

## Release status

GitHub is authoritative for development. Milestones from 0.3.0 through
0.9.x stay on GitHub. The first intended public PyPI release is 1.0.0,
subject to licensing review and explicit approval. TestPyPI rehearsal
is deferred until final stable release preparation and needs separate approval.
See the [versioning policy](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/development/versioning.md) and
[changelog](https://github.com/aazizbau/BD-SolarPV/blob/main/CHANGELOG.md) for release rules and implemented changes.
