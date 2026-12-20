# BD-SolarPV • Step 1.1 independent codebase audit

**Audit date** 20 December 2026 · **Distribution** bd-solarpv 0.3.0.dev0 · **Revision** [3b7f21dc2d8fd1d30f7e4696fee86299ee489e22](https://github.com/aazizbau/BD-SolarPV/commit/3b7f21dc2d8fd1d30f7e4696fee86299ee489e22)

## Executive summary

**Suitable for supervised development with curated, short-interval fixtures. Hold the v0.3.0 release pending corrections.** The local offline example matches all six supplied values. The energy balance closes, the flat-rate arithmetic is correct for its declared assumptions, and independent equations reproduce the AC result. The most consequential weakness is the acceptance of bad observations before simulation. A missing-temperature marker gave plausible, clipped generation. A completed run's recorded capacity could also be changed by editing the caller's input afterwards.

Start with weather quality control at the CSV boundary, followed by immutable run records and independent physical regression cases. Do not extrapolate these results to measured rooftop performance, annual yield, utility settlements or investment returns. Site verification, national data and regulatory implementation are future work outside this baseline.

**Register totals** — 0 critical, 5 high, 12 medium, 6 low. See the [prioritised register](#prioritised-issue-register) for evidence and acceptance tests. No evidence of a broken unit conversion, incorrect basic inverter limit or duplicate flat-rate export credit was found in the tested path.

### Scope, environment and method

- GitHub's commit lookup, local HEAD and origin/main agreed on the full SHA above. Initial working tree clean on main. The user's four green CI results are recorded as supplied. GitHub's workflow-run lookup returned no rows for this SHA, so job logs and resolved runner dependencies could not be independently verified.
- Windows 11 build 26300, existing `.course-env` Python 3.12.16. NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, pvlib 0.16.1, tzdata 2026.6, PyYAML 6.0.5, jsonschema 4.26.0, Shapely 2.2.0, PySide6-Essentials 6.12.1, NREL-PySAM 8.0.0, pytest 9.2.0 and setuptools 84.2.1.
- Reviewed both source trees, app, tests, ten notebook code cells, tracked examples, configuration, package and release files. Line references are relative to that commit. Bare module filenames mean `src/bdsolar/` unless stated otherwise. Course files are in `src/bdsolarpv/`. No coverage instrument or package installation was used.
- Ran the suite with bytecode and pytest's cache disabled and Qt offscreen. Used in-memory scripts, temporary files under Windows Temp and a temporary Git archive of HEAD for packaging. No changes to code, dependencies, tracked fixtures or workflows. No upload, commit or publication. No live weather or tariff services used.
- Reproduce from the checkout in PowerShell with an already provisioned environment.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:QT_QPA_PLATFORM = 'offscreen'
& .\.course-env\Scripts\python.exe -m pytest -p no:cacheprovider -q -rs
& .\.course-env\Scripts\python.exe -m bdsolar run examples/dhaka.json --offline
```

## Architecture inventory

| File and entry points | Responsibilities and assessment |
|---|---|
| `__init__.py:3–18`, `__main__.py:1–3` | Installed metadata with development fallback, ten public symbols including version. Module execution calls CLI. Eager imports load the scientific stack. `api` imports the partially initialised package's version, safe today because assignment comes first. |
| `schemas.py:11–75` | `Scenario` pairs a dictionary and directory. `SiteAssessment` returns IDs, optional reference yield, warnings and period. `Result` contains summary, DataFrame and provenance, with `export` for three files. `load_scenario` parses JSON or safe YAML and validates objects. `migrate_course` maps Dhaka YAML, requiring explicit losses and DC/AC ratio, avoiding a second performance-ratio deduction. |
| `api.py:18–87` | `simulate` resolves a project, reads weather, computes PV and balance, then adds metadata. `sweep` replaces tilt and reruns the entire path. `assess_site` checks coordinates, optionally finds roofs and simulates a standard system. No implicit remote fetch. |
| `sources.py:11–37`, `cache.py:11–33` | `read_weather` returns validated intervals and byte digest. `cache_scenario` copies weather and rewrites paths into content-addressed local JSON. File operations are separate from PV mathematics. |
| `pv.py:8–32`, `billing.py:4–20`, `finance.py:6–33` | `production` copies weather, `balance` adds columns in place, `cashloan` constructs a separate optional model. Cashloan is an explicit Python adapter, outside the standard simulation and balance path. |
| `geo.py:7–29`, `atlas.py:9–40` | `candidates` performs local polygon coverage. `rank_districts` accepts a DataFrame or CSV of pre-aggregated data. Neither changes system sizing. |
| `cli.py:13–77` | `Parser.error`, `parser` and `main` implement argument parsing, run/cache/sweep/site/district rank/ui dispatch, JSON/CSV and error mapping. `--offline` defaults true even when omitted. `simulate(offline=False)` rejects online operation. |
| `ui.py:6–93` | `launch` starts Qt. `create_window` defines `Worker.run` and `Window.__init__/choose/run_project/display/save/closeEvent`. Worker signals deliver results/errors. File choice and export are on the UI thread. Closing is declined during processing. No duplicated PV engine. |
| `src/bdsolarpv/__init__.py`, `solar_physics.py`, `solar_geometry.py` | Retained course namespace. Independent formula exercises and pvlib position/AOI wrappers, detailed below. `app/Home.py:9–19` reads course YAML, samples 288 five-minute positions and displays the maximum geometric elevation in degrees plus a local-time chart. It is a separate Streamlit teaching client. |
| Remaining course files, each line 1 | `battery`, `clear_sky`, `economics`, `inverter`, `irradiance`, `net_metering`, `optimization`, `pv_module`, `reporting`, `rooftop_gis`, `simulation` and `weather` contain only planned-module docstrings. These are preserved teaching placeholders. |
| `examples/client.py:1–8`, `notebooks/*.ipynb` | Client exercises simulate and export. Two lessons and eight weekly starters use course imports or standalone examples. No evidence of a legacy 0.2.0 schema in this revision. Preserve existing course imports. |

The backend imports neither Qt nor Streamlit during normal simulation. Shapely and PySAM imports are deferred. Public service arguments generally have type hints, but nested dictionaries and DataFrame columns are runtime conventions. Billing, CLI, desktop handlers and course mathematics have limited annotations. Separation is strongest between clients and physical computation. Persistence and validation are combined in schemas, district ingestion and scoring share one function, and in-place billing is observable to direct callers. The two namespaces duplicate some position assumptions and should keep separate educational and production contracts.

`scenario.schema.json:5–130` passed Draft 2020-12 schema checking. It requires version 1, lat/lon within ±90/±180°, altitude −500 to 9000 m, positive kWp and DC/AC ratio, tilt 0–90°, azimuth 0–360°, losses 0–1, a weather file, identifier and synthetic/historical/TMY kind. Extra object keys are forbidden. Optional rates must be nonnegative. Optional SHA-256 is 64 lowercase hex characters. The loader rejects non-finite JSON values and reports the first schema error. Version 1 is the input schema, separate from package version. No output schema version is declared. YAML date coercion can yield non-JSON values. Directory resolution, deployment defaults and local configurations are separate from the schema.

## Scientific calculation audit

### Production path

Angles below are degrees at interfaces, converted to radians for trigonometry. Azimuth runs clockwise from north. Power is instantaneous model output representing an interval, energy is integrated over that interval. The table follows execution order.

| Source and implementation | Calculation and units | Interpretation and limits |
|---|---|---|
| `sources.py:11–37`, custom with pandas | Read CSV bytes. Parse explicitly offset start and end to UTC. Δh = (end − start) in seconds / 3600. Each positive half-open interval must start at the previous end. | Preserves supplied order, sub-hourly durations and leap days. Gaps, overlaps, exact duplicate rows, missing values, negative irradiance, load and wind are rejected. No expected start/end coverage or cadence is required. |
| `pv.py:8–14 production`, custom midpoint plus pvlib | t = start + (end − start)/2. pvlib's default NREL NumPy SPA maps UTC time, latitude, east longitude and altitude in metres to apparent zenith z and azimuth A. z = 90° − apparent elevation. | Uses pvlib's altitude-derived pressure and default refraction temperature of 12 °C in this environment. Measured air temperature is used downstream. No terrain horizon. |
| `pv.py:14–22`, `api.py:26–32`, custom | Inputs GHI G, DNI B and DHI D in W/m². Residual ε = G − D − B max(0,cos z) in W/m². Night flag when z ≥ 90° and G+B+D > 0. | Warns when max absolute residual exceeds 100 W/m². Mean B times midpoint cosine is an approximation. Neither decomposition nor reconciliation occurs. |
| `pv.py:15–22`, pvlib isotropic plus custom night mask | For tilt β and array azimuth γ, c = cos z cos β + sin z sin β cos(A−γ). Beam = B max(0,c), sky = D(1+cos β)/2, ground = 0.2 G(1−cos β)/2. Day POA H = sum of these in W/m², otherwise zero. | Constant albedo, unobstructed isotropic sky. No angular optical response, spectral correction, local shade, tracking or rear side. Separate components are discarded. |
| `pv.py:23`, pvlib Faiman | T = Tair + H/(25 + 6.84 v), °C. Wind v in m/s. Heat coefficients in W/(m² K) and W/(m² K)/(m/s). | Generic heat transfer, effectively treating module temperature as cell temperature. Wind measurement height, roof ventilation and module-specific cell offset are unverified. |
| `pv.py:24–26`, pvlib PVWatts DC and custom losses | P₀ = 1000 × capacity_kWp in W. Gross DC = P₀(H/1000)[1 − 0.004(T−25)]. Net DC = max(0,gross DC)(1−loss_fraction) in W. | H serves as effective irradiance. Reference 1000 W/m² and 25 °C, coefficient −0.4%/K. One aggregate derate before inversion. Do not include the same thermal, shading or conversion effects in that fraction twice. |
| `pv.py:27–28`, custom sizing and pvlib PVWatts inverter | r = DC/AC ratio, rated AC C = P₀/r, reference DC L = C/0.96, x = net DC/L. For x > 0, η = (0.96/0.9637)(0.9858−0.0162x−0.0059/x). AC W = max(0,min(C,η × net DC)), zero at zero input. | The division by 0.96 converts the rating to the inverter's DC reference. It does not impose a second efficiency loss. No standby consumption, string limits or equipment-specific clipping curve. |
| `pv.py:29–32`, `api.py:23–38`, custom | Eᵢ = AC W × Δh/1000 kWh. E = ΣEᵢ. Specific yield = E / installed kWp in kWh/kWp. Period = ΣΔh in hours. | Finite AC interval energy required. These are period totals. Nonlinear conversion of mean inputs cannot reconstruct faster fluctuations. |
| `api.py:53–87`, custom orchestration | Sweep recalculates each tilt. Reference system 1 kWp, 23°, 180°, r = 1.2, losses 0.14. Its E in kWh equals numerical yield in kWh/kWp for the same period. | Coordinates must exactly match the project. Rates removed. Candidate roofs do not alter the result. No annualisation or capacity inference. |

### Course calculations retained independently

`src/bdsolarpv/solar_physics.py` uses NumPy and SciPy constants. `_positive` (13–17) requires finite positive operands. These formulas do not supply the production PV path.

| Function and line | Equation, inputs and outputs | Scope |
|---|---|---|
| `photon_energy_ev` 20–21, `cutoff_wavelength_nm` 24–25 | K = hc × 10⁹/e in eV nm. E = K/λ_nm in eV, cutoff λ = K/Eg in nm. | Custom vacuum photon and ideal bandgap threshold, no quantum efficiency. |
| `extraterrestrial_irradiance` 28–30 | G = 3.828×10²⁶ W / [4π(d × 149597870700 m)²] with d in AU, output W/m². | Custom isotropic inverse-square law at stated distance. |
| `module_efficiency` 33–38 | η = output W / (area m² × incident W/m²), dimensionless [0,1]. | Custom ratio at supplied conditions, no temperature correction. |
| `daily_irradiation_kwh` 41–48 | Σ(Gᵢ+Gᵢ₊₁)(tᵢ₊₁−tᵢ)/2000 kWh/m², G in W/m² and t in hours. | SciPy trapezoid on increasing instantaneous samples. No midnight completeness check. Production uses interval means instead. |

`src/bdsolarpv/solar_geometry.py` uses custom NumPy formulas through line 51. Latitude φ north positive, declination δ and hour angle ω in degrees. Inputs and outputs below are educational approximations.

- `_day`, `solar_declination` and `equation_of_time` (7–21) accept days n from 1 through 366. δ = 23.45° sin[2π(284+n)/365]. With b = 2π(n−81)/365, EoT = 9.87 sin(2b) − 7.53 cos b − 1.5 sin b minutes. Fixed 365-day cycle, including leap years.
- `solar_time` and `hour_angle` (24–30) give apparent hours = clock hours + [4(longitude° − 15 × UTC offset hours) + EoT]/60, default offset +6. ω = 15°(apparent hours − 12). No date rollover handling.
- `noon_elevation` and `daylight_duration` (33–40) return 90° − |φ−δ| and 2 acos(clamp(−tan φ tan δ,−1,1)) in degrees divided by 15°/h. Geometric horizon, no refraction.
- `calculate_solar_position` (43–51) uses east = −cos δ sin ω, north = cos φ sin δ − sin φ cos δ cos ω, up = sin φ sin δ + cos φ cos δ cos ω. Elevation = asin(clamped up), zenith = 90° − elevation, azimuth = atan2(east,north) modulo 360°, undefined near vertical.
- `get_solar_position` (54–60) requires timezone-aware timestamps, calls pvlib NREL NumPy with Dhaka defaults and returns a position table. `angle_of_incidence` (63–64) calls pvlib AOI, arccos of the bounded dot product c above in degrees.
- Direct course checks gave 2.254258 eV at 550 nm, 1107.002 nm at 1.12 eV, 1361.166 W/m² at 1 AU and 21.291% for 550 W over 2.583252 m² at 1000 W/m².
- The notebook starters use the above functions, count indexed hours, or demonstrate arithmetic. Week 4 uses kWp × peak sun hours × performance ratio = 18 kWh/day. Week 5 splits signed load residual into positive import and export. Week 6 floors 100 m² × 0.7 / 2.6 m² to 26 modules. Week 7 divides illustrative cost by annual savings for 6.67 years. Week 8 computes mean absolute error of 3.5 kWh. These examples do not implement validated design or finance subsystems.

## Baseline verification

`examples/dhaka.json` and `examples/demo.csv` specify 5 kWp, 23° south-facing, 14% losses, DC/AC 1.2 at 23.8103° N, 90.4125° E, 10 m. The three synthetic intervals span 21 March 2026 11:00–13:00 +06:00 or 05:00–07:00 UTC. No network, resampling, substitution or annual extrapolation.

| Quantity | Supplied CI | Local API | Difference |
|---|---:|---:|---:|
| AC kWh | 6.349994912917744 | 6.349994912917744 | 0 |
| Hours | 2 | 2 | 0 |
| Load kWh | 3.5 | 3.5 | 0 |
| Self-use kWh | 2.9986202618821274 | 2.9986202618821274 | 0 |
| Import kWh | 0.5013797381178728 | 0.5013797381178728 | 0 |
| Export kWh | 3.3513746510356164 | 3.3513746510356164 | 0 |

| Midpoint UTC | Hours | Closure W/m² | POA W/m² | T °C | Net DC W | AC W | Energy kWh | Load kWh |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 05:15 | 0.5 | −6.103 | 804.115 | 49.789 | 3114.844 | 2997.241 | 1.498620 | 2 |
| 05:45 | 0.5 | 0.263 | 873.419 | 52.581 | 3341.362 | 3214.247 | 1.607124 | 0.5 |
| 06:30 | 1 | −2.781 | 887.002 | 53.932 | 3372.713 | 3244.251 | 3.244251 | 1 |

**Independent checks.** Starting from the fixture weather and pvlib SPA angles, scalar trigonometry and the equations above reproduced all subsequent stages without using the pvlib irradiance, temperature, DC or inverter functions. Maximum absolute AC difference was 9.1×10⁻¹³ W. Using separate Cooper/EoT calculations for day 80, latitude 23.8103°, longitude adjustment 1.65 minutes and midpoints 11.25, 11.75 and 12.5 local hours gave 6.348813833 kWh, about 0.019% lower. Approximate geometric zenith differed from SPA apparent zenith by about 0.62–0.68°. This checks scale and conventions. Neither path is an independent field measurement.

The base inverter ceiling is 4166.67 W. At r = 4 all three intervals clipped at 1250 W. Setting loss fraction to 1 returned zero AC. A positive-radiation first row shifted to 01:00 local produced zero and warnings. Replacing an offset timestamp with its UTC equivalent preserved energy. Separate duplicate, overlap, blank temperature and negative load probes were rejected. A synthetic full calendar 2024 in Asia/Dhaka with 8,784 hourly intervals, zero radiation and 1 kWh load per interval returned 8,784 h, 0 generation and 8,784 kWh imports. This probes interval retention only.

## Financial audit

**Interval balance.** `billing.py:4–20` uses AC generation g and simultaneous load l in kWh per interval. Self-use u = min(g,l), grid import i = l−u and export e = g−u. Thus g = u+e, l = u+i and g+i = l+e. In the example u is approximately [1.498620, 0.5, 1], i = [0.501380, 0, 0] and e = [0, 1.107124, 2.244251]. Both supply and demand sum to 6.851374651035617 kWh within floating-point tolerance. Independently summing scalar minima and positive residuals matched reported totals within 2×10⁻¹⁵ kWh. These are energy quantities. They do not imply instantaneous self-consumption or storage.

**Illustrative rates.** For buy rate b = 10 and sell rate s = 3 BDT/kWh, before = bΣl = 35 BDT. After = bΣi − sΣe = 5.013797381178728 − 10.054123953106849 = −5.040326571928121 BDT. Difference = bΣu + sΣe = 40.04032657192812 BDT. Savings above 35 follow unrestricted export value. Negative modeled cost is no proof of a payable credit. Without rates, billing is unavailable. Rates without load are rejected. No fixed charge, VAT, demand peak, time band, settlement, carry or eligibility calculation exists. `configs/bangladesh_tariffs.yaml:1–9` is an unused blank template. No Bangladesh rate or policy was validated.

**PySAM boundary.** `finance.py:6–33` separately accepts 8,760 finite nonnegative AC kW values and N finite annual benefits in the caller's currency for N analysis years. It rejects lifetime output and repeated gen/annual_energy_value fields, assigns caller inputs to Cashloan, passes [0, benefit₁,…,benefitₙ] and returns the raw export. It cannot derive a year from the example. The shape check cannot verify timestamps, kW versus kWh, or match a specific installed capacity. No direct connection from the BDT summary exists.

The `tests/test_optional.py:12–28` fixture uses PySAM 8.0.0 PVWattsResidential defaults, 25 years, 1 kW each hour, nominal benefit 100 per year, zero true-up, installation cost 25,281.8, debt 100%, loan rate 7%, inflation 2.5%, real discount 6.4%, federal/state tax inputs 15% and 7%. These are model inputs, with no demonstrated Bangladesh applicability. The installed energy-value descriptor uses dollars. Money, escalation and discount bases require explicit reconciliation before reuse.

| Independent perturbation | Observed NPV in model currency |
|---|---:|
| Annual value 0, bill difference 100 | −21187.786244 |
| Annual value 100, bill difference 100 | −20210.284381 |
| Annual value 100, bill difference 0 | −20210.284381 |
| Annual value 200, bill difference 100 | −19232.782517 |

For this fixture only, ΔNPV = Σ(t=1…25) 100/(1.064 × 1.025)^t = 977.501864. This independently explains the incremental benefit. It does not validate the total NPV, taxes or all Cashloan modes. No second credit from the supplied bill difference was observed here. Inconsistent arrays still run. Adding the same settlement to both an annual benefit and another cash flow risks double counting.

**Metric availability.** Generic NPV is Σ CFₜ/(1+r)^t including initial cost. IRR is a rate making NPV zero. Discounted LCOE relates discounted cost to discounted generated energy. Payback depends on cumulative cash crossing zero. These are interpretations, not independent implementations of PySAM's detailed methods. The adapter exposed nominal/real LCOE values 24.743657 and 19.645743 in native output units, with IRR, simple and discounted payback NaN. No conversion to BDT/kWh or status for undefined results was verified. Core `simulate` returns none of these project metrics.

## GIS and data audit

- `geo.py:7–29` uses caller-declared WGS84 GeoJSON. Coordinates become Point(longitude, latitude). No projection or distance calculation occurs. It rejects explicit CRS overrides, duplicate stringified IDs, invalid/empty geometry and non-polygons. Polygon and MultiPolygon `covers` includes the boundary. `examples/roofs.geojson` returns A and B at their shared edge, A inside and no candidates outside. No nearest-building inference. Missing inventory, unmatched footprint and missing weather are differentiated. A missing file raises an error. Canopy is flagged unknown, with no empirical shading reduction.
- `sources.py:11–37` reads the whole local CSV and computes SHA-256 on original bytes. `cache.py:11–33` verifies a second read, names files by content digest, uses exclusive creation and compares existing bytes. Replay after removing source and rejection of altered CSV are covered. Editing JSON to 10 kWp while retaining its old digest filename yielded 12.699989826 kWh. Scenario filename verification is absent. The local directory is a trust boundary.
- `api.py:40–50` records original input, UTC observation bounds, Python/package/pvlib/pandas versions, CRS, weather hash and model assumptions, unknown uncertainty and null tariff revision. The provenance file alone is not a portable scenario. CSV headers imply units. Retrieval date is optional free text. Manifest, source licence, equipment revision, quality flags and coverage are not jointly enforced. `examples/manifest.json:1–23` describes two illustrative layers. `DATASETS.md` explains planned checks. No real imagery, weather permissions or derivative redistribution rights were established.
- `atlas.py:9–40` takes one metric, one year and scenario, coverage fractions and district IDs. Allowed values are reference or rooftop yield, capacity MWp and energy GWh. The caller supplies aggregates. A district needs a nonmissing value and positive coverage at least the threshold (default 0.9). Descending average rank uses 1 for highest. Score = 100 × (ascending average rank − 1)/(n−1) for n > 1. Otherwise score is missing. Equal values tie. In `examples/districts.csv`, A 1350 and B 1300 scored 100 and 0, C 1400 at 60% coverage stayed unscored. No absolute suitability interpretation follows.
- **Scaling boundary.** Each point query loads and examines the complete inventory, approximately O(F) per point plus polygon complexity. Repeating Q queries can approach O(QF). Sweep reparses and recalculates each weather series per tilt. Full-year simulation per roof would require roughly 8,760 samples per ordinary hourly year per roof. No spatial index, tile ownership, deduplication across catalogues, area weighting, weather-cell reuse or benchmark for all 64 districts was demonstrated. Pre-aggregated sorting is comparatively small. National capacity, shading, atlas validation and coverage estimation are planned features.

## Packaging audit

`pyproject.toml:1–46` uses setuptools ≥77, Python ≥3.12, distribution `bd-solarpv`, console `bdsolar.cli:main`, source discovery for both namespaces and packaged JSON schema. Metadata, installed version, fallback, CHANGELOG and CITATION.cff agree on 0.3.0.dev0. Legacy import availability does not establish compatibility with installations requesting the former distribution name.

- Core requires numpy ≥1.26, scipy ≥1.12, pandas ≥2.2, pvlib ≥0.12, tzdata, PyYAML ≥6 and jsonschema ≥4.20. SciPy supports retained course functions. UI requests PySide6-Essentials ≥6.7, finance NREL-PySAM ≥8,<9, geo Shapely ≥2 plus GeoPandas, Rasterio and pyproj. Footprint lookup directly needs only Shapely. Weather requests requests, xarray and pyarrow. No live provider was found.
- `all` combines UI, finance, geo and weather via a self-extra. `course` brings matplotlib, JupyterLab, pytest, Streamlit and Plotly. `storage` separately requests unbounded PySAM. `gis` adds Folium and leafmap to geo. `analysis` includes numpy-financial, SALib, Pydantic and ReportLab, separate from runtime JSON Schema validation. `dev` includes pytest, build, wheel and setuptools. Requirements files select course or the expanded development set. `constraints-win-py312.txt` is a platform-specific snapshot, not a universal resolution. Dependency minima and other Python minors remain unverified.
- Built locally using `python -m build --no-isolation` in an external temporary extraction of `git archive HEAD`. The wheel had 34 entries and the source archive 66 including directories. Both contained the schema. Source included named examples, course YAML, tests and selected documentation. The wheel omitted checkout examples. No dependency installation, clean installation, Linux build, live release or source-to-wheel byte reproducibility check was performed in this audit.
- `.github/workflows/tests.yml:8–36` defines Windows/Ubuntu × dev/expanded extras, Python 3.12, offscreen Qt and Ubuntu UI-only libegl1. Tests precede wheel/sdist builds. Both artifacts are force-reinstalled with `--no-deps` in the same runner environment and exercised from runner temp. Tests resolve `src` first. `.github/workflows/testpypi.yml:1–31` is manually dispatched with a separate publishing job and identity permission. Environment approval settings are unverified. Keep it inactive under final-release-only policy.
- `.gitignore:1–30` excludes environments, caches, build outputs, secrets and local data/output trees. Custom export folders and reports outside those rules need manual care. Tracked examples are synthetic. No code licence file or project licence declaration was found. Contributor guidance identifies BSD-3-Clause as a proposal only. Public visibility and a citation file do not settle licensing.

## Testing audit

**29 passed in 4.37 s, zero skips** in the existing Windows environment. Counts include parameterised cases. The following is a source-based test map, not measured line coverage.

| Test path | Evidence and gaps |
|---|---|
| `tests/test_solar_physics.py:5–30` | Six checks. Known photon, cutoff, solar constant, efficiency and trapezoid targets are useful independent arithmetic anchors. Invalid wavelength and repeated time covered. Add nonuniform sampling, shape mismatch, NaN and invalid denominators. |
| `tests/test_solar_geometry.py:7–41` | Nine cases. Seasonal declination, noon/equinox identities, hour angle, undefined azimuth, timezone rejection, one approximate SPA value and AOI. No direct EoT or solar-time tests, little coverage of quadrants, longitude sign, polar limits or day 366. |
| `tests/test_api.py:17–66` | Headless subprocess, aggregate regression, exports, CLI parity, migration, roof ambiguity and sweep. Fixed energy and bill constants are regression anchors of undocumented independent origin. Conservation is a useful physical identity. CLI versus API and sweep versus simulate exercise the same engine. The reference-yield fixture already matches the reference orientation and losses. |
| `tests/test_api.py:68–118` | Digest mismatch, two timestamp failures, ties, coverage, single eligible district, mixed years, offline replay, tamper and leap-day checks. Leap test uses only three rows. No complete annual energy benchmark, corrupted scenario, interrupted write, alternative district metric or provider attribution test. |
| `tests/test_optional.py:12–44` | PySAM snapshot and 8,784 rejection, Qt worker parity and enabled export control. Tests do not independently price cash flows, open a native file dialog, test actual GUI export/failure or assert missing-dependency messages. Optional imports can skip. |

No dedicated direct contract tests for `billing.balance`, `pv.production`, `sources.read_weather` or `geo.candidates` were found. They are exercised indirectly. CLI site, sweep, cache, rank, UI launch, malformed geometry and most negative schema paths are untested by the suite. Streamlit, notebooks, release metadata and installation conflicts are outside pytest. The diagnostic experiments in this report add evidence only. No tests were added to the repository.

## Prioritised issue register

**Severity rubric.** Critical means demonstrated systemic corruption of ordinary valid runs or immediate severe harm. High means silent material errors from plausible inputs or a release blocker. Medium means significant validation, interoperability or reproducibility exposure. Low means localised maintenance or documentation impact. Confirmed denotes observed behaviour or a directly verified omission. Risk denotes a plausible consequence. Unverified means evidence is insufficient to calibrate an assumption. Planned roadmap work is excluded from defect counts. Ordering within groups reflects correction priority.

### High priority

| ID | Severity | Status and evidence | Technical explanation and impact | Recommended correction | Proposed verification |
|---|---|---|---|---|---|
| SCI-001 | HIGH | Confirmed · `sources.py:30–36`, `pv.py:23–28`. Replace the first row's 29 °C with −999 °C. | Finite sentinel passes temperature checks. First interval rises from 1.498620 to 2.083333 kWh at the AC ceiling with no temperature warning. Historical missing values can inflate yield. | Decode source-specific missing markers before modeling. Reject physically impossible values and document plausible-range warnings and units. | Test −999, missing codes, genuine cold observations and Celsius/Kelvin confusion. Require a row-specific failure before PV calculation. |
| ARCH-001 | HIGH | Confirmed · `schemas.py:14–17,44–58`, `api.py:40–50`. Editing the input capacity from 5 to 50 after simulation changed the result's recorded capacity. | Frozen outer object shares a mutable nested dictionary. The same 6.349995 kWh can be exported with an incorrect design. | Snapshot validated inputs at the simulation boundary and isolate summary, provenance and warnings. | Mutate caller data and summary after a run. Compare exported inputs and warnings to the original snapshot. |
| SCI-002 | HIGH | Confirmed · `sources.py:16–22`. Append another `load_kwh` header and value 999 to row one. | pandas renames duplicate headers and selection silently keeps 2 kWh. Duplicate measurement or load channels can select the wrong series. | Validate raw unique header names and exact row widths before pandas inference. Define units and accepted extra columns. | Duplicate load and GHI columns in both orders, add trailing fields and require deterministic rejection. |
| SCI-003 | HIGH | Risk demonstrated · `sources.py:27–29`, `pv.py:9–22,29`. Single 24 h row, G=D=200, B=0, 25 °C, wind 2, load 24. | Midnight-to-midnight on 21 March gave 18.559672 kWh. Noon-to-noon gave zero because the midpoint was night. Duration has no supported upper limit. Daily means can silently misrepresent an entire day. | Specify a tested cadence limit for screening. Reject unsupported aggregates or require a validated disaggregation method. Flag sunrise/sunset crossings. | Compare shifted daily rows, hourly and 5-minute controlled curves around dawn/dusk. Require explicit rejection of daily means. |
| PKG-001 | HIGH | Confirmed release blocker · `pyproject.toml:5–19`, `CONTRIBUTING.md:9–13`, `MANIFEST.in:1–6`. No approved code licence in checkout or archives. | Intended open-source distribution has no confirmed grant or packaged terms. Attribution and reuse conditions are unresolved. | Obtain ownership and maintainer approval, then include the chosen licence and matching metadata. Review dataset terms separately. | Inspect tracked licence text, wheel metadata and both archives for exact approved terms before release. |

### Medium priority

| ID | Severity | Status and evidence | Technical explanation and impact | Recommended correction | Proposed verification |
|---|---|---|---|---|---|
| SCI-004 | MEDIUM | Confirmed warning-only behaviour · `pv.py:14–22`, `api.py:26–32`. Set first-row GHI to 0 with DNI 700 and DHI 120. | Impossible component combination still generated 1.488696 kWh with a closure warning. Aggregate consumers can use suspect totals. | Define severity tiers, scale-aware closure tolerance and a strict mode. Distinguish uncertainty from physically contradictory observations. | Test zero GHI with positive DHI, low sun and a realistic interval-average discrepancy. Verify flagged counts and strict refusal. |
| FIN-001 | MEDIUM | Confirmed · `finance.py:17–33`, `tests/test_optional.py:14–26`. Conflicting annual values and bill arrays executed successfully. | Preventing duplicate keys does not reconcile independently supplied monetary streams. Settlement omission or double counting remains possible outside the tested case. | Require a per-year ledger with a documented reconciliation equation and clearly separate credits. | Reject an unexplained 100-unit mismatch. Verify a separately recorded settlement changes NPV exactly once. |
| FIN-002 | MEDIUM | Unverified units · `billing.py:16–20`, `finance.py:6–33`. Flat rates are BDT while PySAM's annual energy descriptor uses dollars. | Raw results lack currency, scale, nominal/real basis and undefined-metric status. Fixture IRR/paybacks were NaN. Cross-client comparisons can mislabel results. | Specify monetary basis, cost period and native LCOE units. Expose unavailable metrics explicitly. | Verify a consistent rescaling of monetary inputs, defined and absent IRR cases, and strict JSON-safe output. |
| GIS-001 | MEDIUM | Confirmed · `atlas.py:16–39`. DataFrame accepted A and space-prefixed A, year “bogus” and boolean coverage. | These rows were ranked as three eligible districts with the demo's C. Raw uniqueness and one shared value do not ensure district or period identity. | Validate canonical codes, year/period, scenario and numeric nonboolean fields before ranking. Preserve code leading zeros. | Reject padded duplicates, arbitrary years and boolean metrics. Test missing and zero coverage and a documented TMY identifier. |
| GIS-002 | MEDIUM | Confirmed · `geo.py:12–27`. Null and blank IDs returned as “None” and empty text. | String conversion precedes ID checks. Polygon validity alone does not verify coordinate bounds or CRS. Wrong identifiers can undermine selection. | Require valid stable IDs, finite WGS84 coordinate bounds and declared source convention. | Reject null/blank IDs and projected coordinates. Cover holes, shared edges and reversed coordinate order with known fixtures. |
| ARCH-002 | MEDIUM | Confirmed · `geo.py:17–23`, `cli.py:72–77`, `README.md:68–69`. A geometry with type “bad” raised Shapely GeometryTypeError. | CLI exited 1 with traceback instead of its documented JSON input error and exit 2. Broad RuntimeError classification can also mislabel faults as dependencies. | Translate provider errors at their boundary and map explicit categories to stable CLI diagnostics. | Run malformed GeoJSON through a subprocess. Require empty stdout, parseable stderr, exit 2 and no traceback. Check dependency exit 3 separately. |
| ARCH-003 | MEDIUM | Risk · `schemas.py:34–41`, `cache.py:26–32`, `ui.py:79–85`. Files are written directly and sequentially. | Interruption can mix exports from different runs or strand partial cache entries. Export can also replace a same-named input in a selected folder. | Stage writes, validate before replacement, protect source files and expose a completion marker or unique run directory. | Interrupt after CSV creation, retry a partial cache and test same-directory name collisions. Confirm intact previous exports. |
| GIS-003 | MEDIUM | Confirmed · `scenario.schema.json:72–104`, `api.py:40–49,77–85`, `examples/manifest.json:1–23`. Dataset is a string and retrieval time only requires length. | Matching project lat/lon to the query does not establish the weather station's location, interval semantics or licence. Misattribution is possible. | Link weather hash to source coordinates/extent, units, timestamp convention, licence and retrieval metadata. Define separate rules for synthetic and measured data. | Reject wrong-site or out-of-coverage history, malformed dates and mismatched source units. Preserve synthetic sample support. |
| TEST-001 | MEDIUM | Confirmed gap · `tests/test_api.py:22–33,62–65,112–118`, `pv.py:9–31`. Single short aggregate and same-engine comparisons. | Compensating errors in transposition, temperature, losses and clipping could leave the total near the fixture target. | Add independently calculated stage-level cases and retain the aggregate baseline. | Assert horizontal POA closure, tilted beam/sky/ground, fixed-temperature DC, zero/night behaviour, clipping and variable durations at stated tolerances. |
| TEST-002 | MEDIUM | Confirmed gap · `tests/test_optional.py:12–28`, `tests/test_api.py:22–29`. Single preset NPV and aggregate bill values. | An upstream preset change can break the golden number without a model error. Partial imports, exports or inconsistent benefits can escape detection. | Freeze explicit assumptions and include analytic cash-flow sensitivities and interval balance properties. | Check 977.501864 incremental NPV for the stated annuity, all-import, all-export, zero rates, absent rates and missing load. |
| PKG-002 | MEDIUM | Risk · `pyproject.toml:10–13,24–34,44–46`, `.github/workflows/tests.yml:8–36`. Only 3.12, reused environment and source-first pytest. | A dependency already present can hide missing metadata. Other supported Python minors, minimum versions and self-extra resolution remain unverified. | Test fresh artifact environments and explicitly supported dependency combinations. Confirm optional modules actually import in expanded jobs. | Install each artifact independently with declared requirements only. Run a headless client outside checkout, check distribution paths and exercise `.[all]`. |
| SCI-005 | MEDIUM | Unverified · `pv.py:15–28`, `api.py:40–48`. Fixed albedo, Faiman coefficients, temperature slope, nominal efficiency and single losses. | Roof ventilation and component characteristics are unknown. Applying a performance ratio or duplicate inverter/thermal losses inside the aggregate can bias estimates. | Document a loss budget, retain pre-loss DC, cell temperature and clipping diagnostics and calibrate representative roof classes. | Reconcile watts at every stage, perturb one assumption at a time and compare withheld roof measurements by season. |

### Low priority

| ID | Severity | Status and evidence | Technical explanation and impact | Recommended correction | Proposed verification |
|---|---|---|---|---|---|
| ARCH-004 | LOW | Risk · `__init__.py:5–13`, `api.py:10`, `schemas.py:14–32`. Import order and loosely typed containers. | Moving version assignment can break imports. Dictionary field mistakes surface late. | Isolate version lookup and define stable typed input/output records while preserving public names. | Import public modules in fresh processes and check old client fixtures against the declared contract. |
| ARCH-005 | LOW | Confirmed limitation · `cache.py:22–33`, `schemas.py:44–58`. Editing cached JSON in place changed capacity and doubled energy. | Weather is verified, but the JSON filename digest is not checked during replay. A stale content-addressed path can identify changed inputs. | Distinguish editable projects from immutable snapshots and verify the latter on explicit replay. | Change JSON only. Reject altered snapshots while permitting intentionally saved new projects. |
| FIN-003 | LOW | Confirmed extreme input · `sources.py:30–36`, `billing.py:12–20`, `schemas.py:37–41`. A finite load of 1e308 gave infinite before-cost. | Individual finiteness does not ensure finite totals or products. Strict JSON export can fail after computation. | Bound inputs by contract and validate all aggregate results before returning or writing. | Exercise overflow in sums and products, require controlled input errors and no partial output. |
| SCI-006 | LOW | Confirmed course limitation · `src/bdsolarpv/solar_geometry.py:24–51`. Latitude 95° gave a noon elevation and zero daylight for summer. | Analytical helpers lack physical-domain validation. Production schema already bounds latitude. | Document or enforce domains in a future backward-compatible course review. | Test invalid latitude, non-finite solar time and valid polar limits separately. |
| DOC-001 | LOW | Confirmed · `MANIFEST.in:1–6`, `docs/course.md:3–12`, `README.md:121–126`. Course index packaged without notebook targets or Streamlit app. | Extracted sdist readers cannot follow course links or run repository-only commands. | Mark checkout-only resources and link to a versioned repository path or deliberately include the resources. | Check links against unpacked archives and the matching Git revision. |
| DOC-002 | LOW | Risk · `README.md:30–32,90–97`, `sources.py:11–16`, `DATASETS.md:1–16`. Workspace-specific runtime guidance and local paths. | The original nested environment is machine-specific. Absolute file paths are also accepted despite relative-path guidance, reducing portability and exposing local paths in provenance. | Separate local workspace notes from general setup. Explain path handling, export privacy and portable cache use. | Follow setup in a fresh checkout and replay a moved snapshot with no original absolute paths. |

## Recommended corrective sequence

1. **Protect observations first.** Define weather column, missing-marker, range, interval and quality contracts. Capture the demonstrated failures as red tests before corrections. Preserve the six baseline values for valid inputs.
2. **Protect evidence.** Snapshot inputs, record units and data origins, and verify export/cache consistency. Exercise programmatic mutation and interrupted file operations.
3. **Validate physics and money independently.** Add scalar stage references, measured validation protocols, interval balance properties, explicit Cashloan assumptions and monetary reconciliation. Keep illustrative and verified outputs separate.
4. **Harden interfaces.** Validate footprint and district identity, document coverage and handle malformed input consistently across clients.
5. **Resolve release gates.** Confirm licensing, artifact contents, supported environments and release policy. Retain GitHub as the development authority. Leave package publication for the approved final stable release.

## Readiness assessment

| Intended use | Decision at 3b7f21d |
|---|---|
| Contributor development, course exercises, supervised offline examples | Ready within the documented synthetic scope. |
| Public v0.3.0 engineering baseline | Hold until high findings are closed, regression protections are in place and remaining risks are accepted explicitly. |
| Real Bangladesh customer bills, bankable yield, rooftop electrical/structural approval | Insufficient evidence. Requires applicable input data, independent validation and professional review. |
| National ranking or map | Only supplied aggregate scoring demonstrated. No evidence of complete inventory, weather coverage, spatial validation or scalable execution. |
| Package publication | Deferred by project policy. No publication attempted. |

This concludes the independent audit. All corrections and acceptance tests above are proposals only.
