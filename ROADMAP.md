# BD-SolarPV | Engineering and research roadmap

**Design proposal · 19 December 2026 · Baseline 0.2.0**

Build an open Python library for Bangladesh that can answer three questions reproducibly. How much energy would a specified system produce here? What can fit on this roof, and what might it save? How much capacity and energy could a district support under stated assumptions?

This roadmap is suitable for a public repository. Names, interfaces, schedules and acceptance criteria below are proposals. The package has not been published as part of this plan.

**Current policy.** The 0.2.0 description below is historical design context.
The [README](README.md) and [changelog](CHANGELOG.md) describe implemented
features, including offline simulation, weather checks and the Python API.
The milestones below are targets. The [versioning policy](docs/development/versioning.md)
supersedes the early TestPyPI proposal. Development through 0.9.x stays on
GitHub. A TestPyPI rehearsal requires explicit approval during final stable
release preparation. The first intended public PyPI release is 1.0.0.

## 1. Start with the existing application

The 0.2.0 source has a pyproject.toml distribution named bd-solarpv, the bdsolar import and console command, a Qt desktop app, pvlib modelling and an optional PySAM Cashloan adapter. Existing run, sweep and ui workflows should keep working. The current financial example assumes a fixed self-use share, constant BDT, a cash purchase and 8,760 hourly samples. It cannot reproduce a Bangladesh utility bill. The current clear-sky example is a test fixture.

**First public milestone** — install a wheel on a fresh Windows or Linux machine, select a verified pilot roof by coordinates, run a documented historical weather scenario, export an inspectable energy balance, and reproduce the result from a second application without starting Qt.

| Input evidence | Responsible output | What to request next |
|---|---|---|
| Coordinates only | Local climate, standard 1 kWp yield, candidate polygons, data quality | Select a footprint or draw a roof |
| Selected footprint and estimated heights | Gross area, low/base/high usable area, module layout options, shade and energy ranges | Confirm roof planes, obstructions and access |
| Surveyed roof, component data, load and dated tariff | Preliminary string design, time series, bill difference and financial comparison | Structural, electrical and utility review |
| Whole district or country | Comparable resource, technical and scenario-specific economic potential by area | Report coverage, missing sites and uncertainty |

No match must return a valid resource-only result. Multiple plausible matches require selection. Do not silently select the nearest building. Never interpret a missing source tile as no trees, zero height or an empty settlement.

## 2. One Python interface for all clients

Keep all numerical code independent of the CLI, GUI, network and persistence. A service layer resolves inputs, then calls deterministic functions on explicit data. The same service calls should power the built-in UI and third-party desktop, web and GIS clients.

| Proposed module | Responsibility |
|---|---|
| bdsolar.api / schemas | Versioned Site, Roof, System, Weather, Load, Tariff, Finance, Scenario and Result objects |
| bdsolar.sources / cache | Local files and providers, licence metadata, timeouts, cache keys, offline mode and checksums |
| bdsolar.geo / shade | Spatial queries, metric geometry, terrain, surrounding roofs, trees and horizon masks |
| bdsolar.design / pv | Layout, string checks, PV performance, losses and optimisation |
| bdsolar.billing / finance | Bangladesh utility ledger, bill comparison and PySAM adapter |
| bdsolar.atlas | Spatial partitions, scenario lookups, district aggregation, error estimates and map publishing |
| bdsolar.cli / ui | Thin clients with shared field definitions, progress, cancellation and warnings |

**Proposed installation after release** — retain the existing names after checking the PyPI namespace. Base install includes the Python API, CLI, pvlib and file-based simulation. Keep PySAM, compiled GIS libraries and Qt optional so that backend users can install only what they need. Test every advertised combination.

```bash
python -m pip install bd-solarpv
python -m pip install "bd-solarpv[geo,finance]"
python -m pip install "bd-solarpv[all]"
```

**Proposed client contract** — these are design examples, not commands available in 0.2.0. The example site is illustrative. The local project determines the weather, roof choice and design assumptions.

```python
from bdsolar import assess_site, simulate, rank_districts

site = assess_site(lat=23.8103, lon=90.4125, data="pilot-v1")
print(site.candidates, site.reference_yield, site.warnings)
result = simulate("selected-roof.json", offline=True)
result.export("outputs/roof")
table = rank_districts("atlas-v1", metric="reference_yield")
```

```bash
bdsolar data fetch --area pilot --manifest pilot-v1
bdsolar site --lat 23.8103 --lon 90.4125 --format json
bdsolar design selected-roof.json --objective max-npv
bdsolar run selected-roof.json --finance --out outputs/roof
bdsolar atlas build --area BGD --scenario baseline --resume
bdsolar district rank --metric reference-yield --format csv
bdsolar ui
```

Every CLI analysis must have an API equivalent. Keep JSON on stdout, progress on stderr and stable error codes for automation. The UI should offer a map, selectable buildings, editable roof and load inputs, scenario comparison, energy losses, cash flow and export. Run long jobs outside the GUI thread. Support Bangla labels and English identifiers.

Every run should emit an input snapshot, units, coordinate system, software versions, dataset identifiers, observation times, retrieval times, tariff revision, missing-data flags, assumptions, uncertainty and a digest of each source. Keep private coordinates, utility bills and meter identifiers out of public logs and fixtures.

## 3. Data acquisition and quality

| Layer | Starting source and method | Key check |
|---|---|---|
| Footprints | [Google Open Buildings V3](https://sites.research.google/gr/open-buildings/) as a first candidate. Compare [Microsoft Global ML Building Footprints](https://github.com/microsoft/GlobalMLBuildingFootprints) where available. Support surveyed GeoJSON and GeoPackage | Test omission, merged buildings and area bias by roof type. Resolve overlaps with spatial matching and provenance. Do not sum overlapping catalogues. |
| Building heights | [Open Buildings Temporal V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1) and surveyed overrides | Height is relative to terrain. The 2016–2023 raster has 4 m effective detail despite 0.5 m sampling. Flag small, merged and newer buildings. |
| Vegetation | [Meta and WRI CHMv2](https://registry.opendata.aws/dataforgood-fb-forestsv2/) height tiles and image dates | Read the neighbourhood around each roof. Classify missing tiles separately. Check localisation, canopy overlap, image age and tall-tree errors against field samples. |
| Terrain | Surveyed ground elevations where possible. [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) for regional horizon context | This is a surface model. Adding building or tree heights directly to its urban elevations can count obstacles twice. |
| Weather history | [ERA5-Land](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land), [PVGIS TMY](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-tools/pvgis-typical-meteorological-year-tmy-generator_en), user stations | Start with 2015–2024 as a fixed ten-year comparison period if complete. Use identical years across districts. Keep TMY and individual years separate. |
| Recent radiation | [Himawari via Open-Meteo](https://open-meteo.com/en/docs/satellite-radiation-api) when permitted | Pilot Bangladesh coverage and delay. The nominal interval is 10 minutes with about 30 minutes of latency. Retain valid time and freshness. Check [API terms](https://open-meteo.com/en/terms) before deployment. |
| Forecast | [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data) for rolling forecasts | Preserve model cycle and lead time. Verify required fields in each feed. Evaluate forecasts against later observations. |
| Administrative | Official licensed district boundaries with BBS code crosswalk. [geoBoundaries](https://www.geoboundaries.org/) as a candidate fallback | Check release year, geometry validity, level, codes and 64 district identities. Assign each roof once. |
| Local validation | [Feni ground measurements](https://energydata.info/en/dataset/bangladesh-solar-radiation-measurement-data), [Dhaka roof sample](https://energydata.info/dataset/dhaka-rooftop-solar-potential-mapping), consented inverter and meter data | The Dhaka study is a comparative estimate. The Feni observations do not establish national accuracy. |
| Independent comparisons | [Bangladesh Global Solar Atlas layers](https://datacatalog.worldbank.org/search/dataset/0039840/bangladesh-solar-irradiation-and-pv-power-potential-map), [Hasan et al. 2024](https://doi.org/10.1016/j.esd.2024.101511) | Align years, roof eligibility, losses and spatial coverage before interpreting differences. |

Test actual files and licence terms at ingestion. A provider entry in this plan does not establish complete national coverage. For each source, store its licence, attribution text, update cadence, geographic extent, units, missing value conventions, retrieval route and permission to redistribute derivatives. Use a data manifest rather than bundling bulk files in a wheel.

For weather, store timezone-aware UTC timestamps and explicit interval boundaries, then use Asia/Dhaka for billing and reporting. Convert accumulated radiation to interval means using the provider's reset convention. Where only GHI is available, estimate DNI and DHI with a tested decomposition model and label the estimates. Check irradiance closure, night values, missing intervals and leap years. Integrate power using actual interval duration. Preserve 8,784-hour years in history and use a documented normalisation or a supported financial pathway where a model requires 8,760. Never silently remove a day or replace missing historical weather with clear sky.

## 4. Technical and financial computation

1. Query polygons around the coordinate. Use a suitable local projected CRS for lengths and layout, and an equal-area approach for regional totals. Keep the original source features and edit history.
2. Treat the footprint as a starting plan area. Separate flat RCC, sloped sheet, industrial and unknown roofs. Represent stairs, tanks, access, setbacks, row spacing and obstructions. Fit integer module rectangles in portrait and landscape. When only footprint data exist, use calibrated scenarios and flag unresolved features.
3. Use a common vertical reference. For each roof sample, calculate the obstruction angle as atan2(obstacle top elevation minus panel elevation, horizontal distance). Compare the horizon at the solar azimuth with solar altitude. Model blocked direct radiation and diffuse sky loss separately. Evaluate tree transmissivity and partial shading sensitivity. Validate against rooftop horizon photos or measured geometry. Do not count shading again in aggregate losses.
4. Retain fast PVWatts for screening. Add [pvlib single-diode models](https://pvlib-python.readthedocs.io/en/stable/user_guide/modeling_topics/singlediode.html), alternate transposition and temperature models for detailed design. Track the equipment datasheet revision. Check cold Voc, hot and cold operating voltage, MPPT current, string count, clipping, cable losses, mismatch, soiling and downtime. Keep engineering review separate from modelled suitability.
5. Optimise feasible alternatives for AC energy, NPV or self-consumption under area, equipment, budget and verified connection limits. Publish several trade-offs, rejected alternatives and reasons. Treat storage and backup dispatch as a later extension.
6. Align AC generation and customer load on the same intervals. Compute self-use as min(load, generation), imports as positive residual load and exports as positive surplus. Run the bill twice with the same load, first without PV and then with PV.
7. Build an independently tested Bangladesh electricity ledger from dated official rules. Start with the [2025 guideline](https://www.nshd.sreda.gov.bd/uploads/p/1767673466.pdf) and [Power Division source](https://powerdivision.gov.bd/pages/files/6948fac3559d93a15090eea0). Verify amendments and BERC tariff orders before activating any profile. Account for eligibility, utility, voltage, class, time bands, fixed and demand charges, applicable maintenance deductions, credit carry and settlement. Test quarter boundaries, zero balance, rate changes and missing tariffs. If a rule is missing, return an explicit scenario or unavailable status.
8. Pass net annual bill differences and separately reconciled settlement payments to [PySAM Cashloan](https://nrel-pysam.readthedocs.io/en/main/modules/Cashloan.html) once. Recalculate the bill under degradation where rates or credits are nonlinear. Track CAPEX, maintenance, inverter replacement, financing and taxes only when specified. Report constant or nominal BDT consistently. Validate NPV, LCOE and cash flows independently. Add project and equity IRR with warnings for ambiguous or absent roots. Separate owner-financed and third-party OPEX contract cash flows.

## 5. National atlas and district comparisons

Use a two-level computation. Simulate resource cells and representative combinations of orientation, tilt, equipment and shading. Reuse their annual or monthly yields for roofs with similar characteristics. Run full hourly calculations for selected roofs, high-value projects and a stratified independent error sample. Use representative time series for bill modelling because nonlinear tariff effects disappear in annual totals.

- Store buildings in partitioned GeoParquet, raster sources as window-readable GeoTIFFs, weather in chunked Zarr or Parquet, and query pilot areas with DuckDB Spatial. Add distributed workers only after profiling.
- Use overlapping tile margins for shadow calculations, then count each roof only in its owner tile. Cache by data version and scenario. Support failed-tile retries and incremental replacement. Pilot benchmarks should report runtime, memory, storage, data egress and extrapolation uncertainty per 1,000 roofs.
- Publish a versioned planning grid such as 1 km, district CSV and GeoPackage, and an optional PMTiles preview. State the weather grid's native resolution. A fine map grid does not add meteorological detail. Separate restricted data from public aggregates.
- Separate gross technical potential from additional potential. Deduct existing PV only where coverage and installation matching are verified. Treat distribution hosting capacity as unknown unless feeder studies are available.

| District question | Primary measure | Interpretation |
|---|---|---|
| Where does the same system produce most? | Area-weighted mean standard-system kWh/kWp/year over comparable eligible cells, same 1 kWp design, no near shading | Resource comparison isolated from roof density |
| What is the actual mix of roofs likely to deliver? | Sum of roof AC kWh divided by sum of DC kWp | Capacity-weighted rooftop yield including local shade |
| How much fits and how much energy results? | Sum of fitted DC kWp divided by 1,000 and sum of annual AC kWh divided by 1,000,000 | MWp and GWh/year under the named scenario |
| Where is deployment attractive? | Capacity with positive NPV and median NPV/kWp by customer profile | Scenario-specific economics. Unknown customer classes remain separate. |

For metric x, give eligible districts a relative score of 100 × (ascending average rank − 1) / (eligible count − 1). Report raw values, number ranked, ties, comparison year and coverage. Use no score for fewer than two eligible districts. Never force low-coverage districts to zero. Show rank ranges across years and plausible roof, shade and price scenarios. Publish a combined index only with explicit user-selected weights and sensitivity analysis.

## 6. Validation and release gates

| Test | Evidence required before scaling |
|---|---|
| Roof inventory | Independent spatial blocks across dense Dhaka, peri-urban or rural Mymensingh, coastal Feni and later hill, industrial and other settlement types. Report precision, recall, IoU and usable-area error by type. |
| Radiation and generation | Compare against QC station records and independent metered roofs. Report bias, MAE and normalised RMSE by season. Record outages, curtailment and sensor alignment. Separate calibration and test sites and years. |
| Canopy contribution | Compare identical roofs with no local shade, building-only shade and combined tree/building shade. Retain the more expensive model where it improves held-out estimates. |
| Finance | Reproduce published billing examples and anonymised utility bills to documented rounding accuracy. Verify that credits and payments are never counted twice. |
| Atlas | Compare accelerated estimates with full simulations on withheld roofs. Require no duplicate IDs, no unflagged missing tiles and district totals reconciling to the national result. |
| Interfaces | For identical inputs, API, CLI and GUI must agree within a declared numerical tolerance. Test no-network replay and old project migration. |

Use site or spatial-block resampling for uncertainty. Set numerical acceptance thresholds from pilot measurement quality before scoring held-out sites. Distinguish scenario bounds from probabilistic P50/P90 energy estimates. Release screening results with coverage flags while field validation is incomplete.

## 7. Milestones and release practice

Planning estimate for one lead developer with intermittent GIS, PV engineering and utility review. Field access can extend the schedule. The national release depends on validation and compute benchmarks.

| Period | Proposed version | Deliverable and acceptance gate |
|---|---|---|
| Weeks 1–4 | 0.3 | Public API, project schema migration, wheel and sdist, CI and GitHub milestone review. External Python client and CLI reproduce the same fixture. |
| Weeks 5–8 | 0.4 | Historical and TMY data, quality flags, coordinate-only reference yield and local cache. Replay the Feni weather evaluation offline. |
| Weeks 9–14 | 0.5 | Footprint selection, roof edits, preliminary layouts, neighbouring buildings and canopy pilot. Report ablation results. |
| Weeks 15–20 | 0.6 | Component catalogue, string feasibility, multiple orientations, energy losses and optimisation. Test against known designs. |
| Weeks 21–26 | 0.7 | Bangladesh bill ledger and PySAM integration, verified tariff fixtures, BDT cost comparisons and sensitivities. |
| Weeks 27–32 | 0.8 | Recent satellite feed, forecast adapter, interactive desktop workflow, stale-data tests and documented sample client. |
| Months 9–12 | 0.9 beta | Resource and roof maps for representative districts, district metrics, uncertainty, storage and runtime benchmarks. |
| Months 13–18 | 1.0 candidate | National atlas with all 64 district records, explicit data gaps, independent validation report and stable public API. |

### Proposed risk assignments after Step 1.7E.4

Review the [v0.3.0 scope](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/development/v0.3.0_scope.md)
and [residual risk register](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/audits/04_v0.3.0_residual_risk_register.md)
in the repository. These proposals preserve the schedule above and require
maintainer review. The documents are checkout resources.

| Target | Proposed priority |
| --- | --- |
| 0.3.0 | Review privacy, attribution, candidate evidence and residual decisions before approval. |
| 0.4.0 | First bind historical and TMY adapters to source metadata, location, time, units and rights. Add thermal model comparisons, clipping diagnostics and explicit loss accounting. Test dependency floors, strengthen API contracts, replay evidence and error handling. Review teaching boundaries. |
| 0.5–0.6 | Evaluate Google Open Buildings and Meta/WRI canopy height, rooftop shading and automated module placement. Assess bifacial PV modelling after component and geometry checks. |
| 0.7–0.8 | Validate Bangladesh-specific tariffs and net metering against reviewed bills. Retain forecast and desktop work. |
| 0.9–1.0 | Require independent measured-data validation and uncertainty review. Progress from district pilots to a national rooftop solar potential atlas covering all 64 districts with explicit gaps. |

### First four GitHub milestones

1. **Week 1** — audit distribution and import names, maintain the README, contribution and citation guidance, changelog, dataset notices and versioned scenario schema. Record energy and financial regression fixtures. The maintainer approved BSD-3-Clause software and [component terms](LICENSING.md) on 26 December 2026.
2. **Week 2** — expose a small typed public API, migrate 0.2.0 inputs, add JSON errors and an independent client example. Verify that a headless import never loads Qt.
3. **Week 3** — build data manifests, provider mocks, offline caching, a footprint selection fixture and one deliberately ambiguous point. Inventory actual imagery and station dates before allocating field effort.
4. **Week 4** — test clean wheel and sdist installs on Windows and Linux. Verify optional PySAM and GIS dependency support for each Python version. Verify attribution and prepare a GitHub milestone for maintainer review.

Use [PyPA packaging guidance](https://packaging.python.org/en/latest/tutorials/packaging-projects/) and [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/) with GitHub Actions. Keep code versions separate from atlas, rule and data releases. Do not store API secrets, private roof records or national rasters in the source distribution.
