# Dataset notices

The examples use invented weather, loads, roof shapes, rates and district IDs.
No weather archive, public building inventory, canopy raster, tariff or customer
records ship in the wheel. See [the example inventory](examples/manifest.json)
and [planned sources](ROADMAP.md#3-data-acquisition-and-quality).

Before ingesting a real source, record its version, provider, license, attribution,
retrieval time, permitted redistribution, geographic coverage, CRS, units, temporal
resolution, observation times, missing codes and SHA-256 digest. Treat absent
tiles as unknown. Keep bulk files and private inputs in ignored directories under
`data/`. Review exports for coordinates, file names, loads and charges before sharing.

Candidate layers include Google Open Buildings, Meta/WRI CHMv2 and ERA5-Land.
Verify rights and coverage for each pilot area before enabling a provider.
Do not combine terrain, surface and relative heights without a common datum.
