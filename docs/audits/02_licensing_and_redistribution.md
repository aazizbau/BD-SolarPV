# Licensing and redistribution audit · Step 1.6A

**PKG-001 remains a high-priority release blocker.** No licence selected.
This evidence review covers 0.3.0.dev0 at
`78fec0c0c000e681b50db44c51e45707842d9d82`. It establishes neither ownership
nor legal compatibility. See the [inventory](../licensing/dependency_inventory.csv)
and [pending decisions](../licensing/release_checklist.md).

## Scope and provenance

`git ls-files` listed 113 files before this follow-up. `git shortlog -sn HEAD`
showed 20 commits under one identity, aazizbau. History starts with the
course scaffold dd446da and package development dcca1ab. CITATION.cff credits
“BD-SolarPV contributors” collectively. Neither a Git identity nor a citation
identifies the rights holder. [Contribution guidance](../../CONTRIBUTING.md)
calls for permission checks but supplies no executed grants. No separate
assignment, contributor agreement or root licence was located in the tracked tree.

The following groups share that limited authorship evidence. No project
licence or per-file grant was found for any group. Retain existing credits
pending confirmation. W and S mean observed in the wheel and sdist respectively.
Repository visibility alone is not clearance to redistribute.

| Component and paths | Origin evidence and third-party exposure | Distribution and outstanding action |
| --- | --- | --- |
| Application, src/bdsolar including scenario.schema.json | Package history from dcca1ab, later adapter and QC changes. External libraries called through imports. JSON Schema dialect reference | W/S. Confirm implementation and schema authorship and any adapted snippets |
| Course, src/bdsolarpv and app/Home.py | dd446da course lineage, solar physics and geometry exercises, external library calls | Both packages W/S, app repository only. Confirm instructor, course and institutional permissions before including course modules |
| Documentation, root Markdown, CITATION.cff, docs and data/README.md | Project narrative, audits, reported experiments, provider links and scientific references | Selected S, README also in metadata. Confirm text, tables, citation credits and separate documentation terms |
| notebooks/*.ipynb and notebooks/README.md | Ten course notebooks, code and prose. Cell inspection found zero saved outputs and zero attachments | Repository only. Trace teaching examples and retain upstream attribution where required |
| configs, pyproject.toml, constraints*, requirements*, MANIFEST.in, dotfiles and .github/workflows | Project settings and standard tooling patterns. Tariff fields unfilled. Workflows call external actions | S includes simulation YAML, build manifest and pyproject. Verify any borrowed templates and configuration values |
| examples and synthetic data | dcca1ab package examples, client integration and illustrative records below | All six S only. Confirm creator permissions and dataset terms |
| External data, data/* | Placeholders and guidance only | No bulk source found. Clear each provider independently |
| Scientific methods, README, quality.py, pv.py, course geometry, benchmark docs | Method references and derived comparisons below | Preserve citations and trace implementation separately in W/S and repository |
| tests/*.py | Project tests, synthetic values and upstream-derived model parameters, especially f671252 and 0968025 | All 16 S. Review fixture extraction and any upstream notice obligations |
| scripts/verify_install.py | Project verification logic calling PySAM preset and other optional APIs | Repository only. Verify example origins and preserve references |
| Images, illustrations, journal figures, fonts | No tracked graphics or font files, embedded notebook assets or obvious Markdown image inclusions identified | None identified in W/S. Audit future UI resources, map tiles and report fonts |
| Third-party code | No distinct vendor tree or separately identifiable copied library found. Snippet provenance remains uncertain | No identified vendor payload in W/S. Obtain contributor disclosure before clearance |
| Generated files, outputs, reports and archives | Placeholder directories tracked. Build backend generates metadata and setup.cfg | No tracked distribution binaries. Review each generated archive and keep private exports excluded |

### Scientific provenance limits

Text and filename searches covered copyright, licence, copied/adapted material,
presets, URLs, imagery, attachments and encoded content. This is a first-party
review without exhaustive external similarity matching. No obvious replicated
paper figure, journal table or extended external documentation extract was
identified. Confirm the source of course prose, sample implementations,
tables and any assisted or externally supplied work with the maintainers.

* [README](../../README.md) cites Long and Dutton's BSRN QC tests and describes
  differences for interval means. The adaptation in f003af1 uses numerical
  thresholds. Preserve the reference and confirm whether any expression,
  code or layout was taken from the reference.
* Calling pvlib for solar position and PVWatts, using equations or citing a
  paper is different evidence from reproducing a source listing, table or
  illustration. Verify copied expression independently of scientific validity.
* [Cashloan regression](../validation/financial_regression.md) and
  [fixture](../../tests/test_finance_regression.py) reproduce parameters
  associated with PySAM 8 residential defaults. The optional test and
  installation probe access the preset at runtime. Check provenance and
  applicable notices for the explicit parameter selection before sdist release.

## Dataset register

[DATASETS.md](../../DATASETS.md) declares invented values. The
[manifest](../../examples/manifest.json) attributes demo.csv (three timed
weather and load records) and roofs.geojson (two flagged synthetic polygons)
to “BD-SolarPV example”. The three districts.csv rows A–C say synthetic.
That file is absent from the manifest. dhaka.json contains illustrative
coordinates, system settings and rates. Confirm coordinate provenance and
privacy, add the district fixture and document scenario terms before release.
Synthetic descriptions are consistent across the files checked, without
independent author attestations or a dataset licence.

[Roadmap](../../ROADMAP.md) candidates only, with redistribution unverified:

* Google Open Buildings, Meta/WRI canopy height, surface elevations and roof
  studies would need separate rights for features, rasters and derivatives.
* ERA5-Land, PVGIS, Open-Meteo/Himawari, ECMWF, station and Feni observations
  need edition, service, caching and downstream export checks.
* Official administrative boundaries, BBS crosswalks and fallback geoBoundaries
  need source-specific approval. District placeholders contain no boundaries.
* Obtain consent for meter and inverter records. Review solar atlas layers
  and publications separately. No external weather archive, measured roof
  inventory, canopy raster or boundary layer was identified or downloaded.

For each acquisition record the provider, product, edition, URL, terms and
date, exact attribution, access restrictions, raw and derived redistribution
permissions, commercial and caching conditions, geographic coverage, CRS,
units, timestamps, checksum, privacy review and approval evidence. Carry
credits into maps, exports and documentation. Keep uncertain data out of releases.

## Archive evidence and distribution paths

Built with Windows CPython 3.12.16 using `python -m build --no-isolation
--outdir <temporary-directory>`. Inspected ZIP and tar regular files separately
and parsed metadata before automatic cleanup. Counts exclude directories.

| Scenario | Evidence or additional review |
| --- | --- |
| A · Git source | Includes notebooks, workflows, course app, configs, tests and documentation. No vendored dependency tree detected. Review all tracked content, including files omitted from builds |
| B · bd_solarpv-0.3.0.dev0-py3-none-any.whl | 36 files. bdsolar has 15 Python files plus schema, bdsolarpv has 15 Python files, dist-info has five entries. README description in METADATA. No standalone docs, examples, datasets, tests, native libraries or separate dependency code |
| C · bd_solarpv-0.3.0.dev0.tar.gz | 71 files. Same 31 package files, 16 tests, six examples, configs/simulation.yaml, docs/course.md, README, ROADMAP, CHANGELOG, CONTRIBUTING, DATASETS, CITATION.cff, MANIFEST.in, pyproject.toml, generated setup.cfg, PKG-INFO and six egg-info files. No notebooks, desktop installer, external datasets or dependency binaries |
| D · Future Windows standalone | Inventory embedded Python, runtime DLLs, Qt plugins and bindings, solver libraries, fonts and installer. Review runtime redistribution, replacement and notice delivery |
| E · Future Linux bundle | Inspect shared objects, static links, Qt plugins, platform libraries, package licences and user replacement mechanisms per target |
| F · Future container | Inventory base image, OS packages, pip artifacts, caches, copied build layers, data, fonts and service assets. Review source and notice delivery before registry distribution |

Wheel METADATA and both sdist PKG-INFO entries report metadata 2.4,
version 0.3.0.dev0 and 34 Requires-Dist entries. No licence fields or
licence files were present. Reconsider the size of the rights review for
course modules in both archives and fixtures in S before changing packaging.
No obvious keys, personal home paths, private records or environment files
surfaced in member review and targeted string scans. Coordinates and loads
still merit manual review. This was not a comprehensive secret scan.

## Dependency evidence

The CSV separates 30 external projects across 33 declarations including
the build backend. Core is required, all other runtime groups are optional.
The two internal bd-solarpv references compose all (ui, finance, geo,
weather) and gis (geo). They add no external project of their own.
Repeated requirements for PySAM, pytest and setuptools are intentional.

Version-specific PyPI JSON links identify inspected releases, not pins.
Windows installation metadata and licence texts were checked where available.
For ten absent packages the review used release metadata and root licence
text from checksum-checked upstream sdists without installation. Text checks
identify licence families and notice markers, not a full component clearance.
PySide6-Essentials and Streamlit rely on metadata for the stated version.
Matplotlib has custom terms. NumPy declares a compound expression. SciPy's
main BSD terms do not cover every embedded component. ReportLab's general
BSD label was checked against the non-endorsement text. No automatic
classifier is treated as proof of a complete binary licence.

### Native and transitive review before bundling

* Observed Qt6 DLLs with PySide6. Resolve the binding licence choice,
  Shiboken, each Qt module and plugin, commercial terms if relevant, and
  [Qt's LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations).
  Check notices, library source availability, relinking, replacement and
  reverse-engineering rights where applicable. Dynamic loading alone is
  insufficient evidence of compliance.
* Shapely shipped GEOS DLLs and a separate GEOS notice. Inventory Rasterio's
  GDAL drivers, codecs and pyproj's PROJ database and grids for each OS.
  Those two binary sets were not inspected locally.
* PyArrow contained Arrow C++ DLLs. Review codecs, optional services and
  third-party notices. PySAM included SAM_api, HiGHS, SCIP and protobuf
  DLLs. Review SSC, solver and runtime terms independently.
* NumPy and SciPy included OpenBLAS. Review compiler runtimes, runtime
  exceptions and MSVC redistribution. Check LibYAML, HDF5 via h5py,
  certificate stores, time-zone data, browser scripts and font licences
  in the actual resolved environment. Future deliverables need their own
  versioned component inventory, including static code and transitive assets.

## Candidate terms for discussion

All four permit commercial use, modification and redistribution subject
to their respective terms. The comparisons below address the project's
own proposed code grant only. They cannot clear upstream or data rights.

| Authoritative text | Redistribution and attribution | Patents | Copyleft and source |
| --- | --- | --- | --- |
| [BSD-3-Clause](https://spdx.org/licenses/BSD-3-Clause.html) | Retain notices, conditions and disclaimer in source and reproduce with binaries. Restricts endorsement using contributor names | No express grant | Permissive, no general source delivery duty |
| [MIT](https://spdx.org/licenses/MIT.html) | Include copyright and permission notice with copies or substantial portions | No express grant | Permissive, no general source delivery duty |
| [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) | Supply terms, mark modified files, preserve applicable notices and propagate relevant NOTICE credits when present | Express contributor patent grant with litigation termination provisions | Permissive, no general source delivery duty |
| [GPL-3.0-only](https://spdx.org/licenses/GPL-3.0-only.html) | Retain notices and terms and identify changes. Review work boundaries and object distribution method | Contributor patent provisions and downstream protections | Strong copyleft for conveyed covered works. Provide corresponding source as required, plus installation information where applicable |

BSD and MIT suit reusable libraries and proprietary GUI embedding where
permissive reuse is desired. BSD adds a non-endorsement condition. Apache
offers explicit patent terms with additional notice administration. GPL
supports reciprocal distribution of covered modifications. Evaluate combined
GUI works individually, particularly where closed redistribution is desired.
Private research use differs from conveying a combined application.

All four can support academic research. Request scholarly citation separately
from required notices. Institutions and governments should check procurement,
authority to grant rights, name use, patent policy and source delivery capacity.
No blanket institutional approval follows from this comparison.

**Preliminary recommendation.** Keep the roadmap's BSD-3-Clause candidate
for discussion alongside Apache-2.0 if patent terms matter. Obtain ownership,
scope and contributor decisions first. No option is adopted by this audit.
