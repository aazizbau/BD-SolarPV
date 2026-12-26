# Dataset notices

## Approved register · 26 December 2026

Only the following original synthetic datasets are dedicated under
[CC0-1.0](LICENSES/CC0-1.0.txt). Attribution is appreciated for scientific
reproducibility and is optional. The identifiers match the source manifest.

| Path under examples/ | Identifier | Original BD-SolarPV demonstration content |
| --- | --- | --- |
| demo.csv | demo-v1 | Three invented Dhaka intervals of irradiance (W/m²), air temperature (°C), wind (m/s) and load (kWh per interval) |
| roofs.geojson | pilot-roofs | Two invented polygons and properties around illustrative Dhaka coordinates (EPSG:4326 degrees). Any upstream location references are excluded |
| districts.csv | districts-v1 | Fictional A–C districts, 2025 coverage fractions and annual reference yield (kWh/kWp) |

The source also includes dhaka.json, an illustrative scenario configuration
with a reference to demo-v1, site coordinates, system settings and rates.
It is outside CC0. Original executable example code in client.py is
BSD-3-Clause. The manifest describes provenance. Neither directory membership
nor a synthetic flag confers a dedication. External coordinates, PySAM-derived
parameters and third-party data remain outside the register.

**Original scientific research datasets** — Separate review and explicit approval required.
External datasets retain their own terms and attribution obligations.
See [licensing scope](LICENSING.md). Only the register notice ships in the
wheel. Example files and their manifest are available in the source archive.

## Provider review

The examples use invented weather, loads, roof shapes, rates and district IDs.
No weather archive, public building inventory, canopy raster, tariff or customer
records ship in the wheel. See [the example inventory](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/examples/manifest.json)
and [planned sources](https://github.com/aazizbau/BD-SolarPV/blob/main/ROADMAP.md#3-data-acquisition-and-quality).

Before ingesting a real source, record its version, provider, license, attribution,
retrieval time, permitted redistribution, geographic coverage, CRS, units, temporal
resolution, observation times, missing codes and SHA-256 digest. Treat absent
tiles as unknown. Keep bulk files and private inputs in ignored directories under
`data/`. Review exports for coordinates, file names, loads and charges before sharing.

Candidate layers include Google Open Buildings, Meta/WRI CHMv2 and ERA5-Land.
Verify rights and coverage for each pilot area before enabling a provider.
Do not combine terrain, surface and relative heights without a common datum.
