# Building footprint validation

Step 1.7B covers local point queries against a caller-supplied pilot
inventory. Install the geo extra for spatial selection. The core package
can still validate query and document structure without importing Shapely.

## Input conventions

* Call `assess_site(lat, lon, footprints=path)` or
  `bdsolar.geo.candidates(lat, lon, path)` with finite real numbers.
  Latitude spans −90 to 90 degrees and longitude −180 to 180 inclusive.
  The API rejects booleans and numeric strings. CLI coordinate arguments
  are parsed as numbers.
* Supply UTF-8 WGS84 GeoJSON. A FeatureCollection has a features array.
  Each Feature requires an id, a properties object or null, and a geometry.
  CRS overrides on these objects are rejected. An empty collection is valid.
* Use a printable, nonempty string without outer whitespace or an integer
  for each ID. Boolean, null, missing and floating-point IDs are invalid.
  Integers become decimal strings. IDs must be unique after Unicode case
  folding followed by NFC normalization. Thus 1 and "1" conflict, while
  "01" remains distinct. Displayed strings keep their original spelling,
  including Bangla. IDs are never generated.
* Geometry positions use **longitude first**, then latitude. Optional
  finite height is ignored for selection. Use consistent dimensions per
  geometry. A Polygon contains an exterior ring followed by zero or more
  holes. A MultiPolygon contains one or more such polygons.
* Each ring needs at least four positions, three distinct horizontal
  points and identical first and final positions. Every component and hole
  is checked. The reader does not close, swap, reproject or repair inputs.
  Shapely checks topology, including self-intersections and invalid holes.
  Any invalid feature fails the inventory, even outside the query point.

## Selection and worked examples

Shapely's planar `covers` predicate includes the exterior boundary and
the boundary of a courtyard. A point strictly inside the courtyard is
excluded. Any component of a valid MultiPolygon can match. Separate
features can overlap or share edges. Results include all matching IDs
sorted as strings, regardless of input order. The API warns
“Multiple footprints match. Select a roof explicitly.” No match and no
inventory have distinct warnings.

Run the following with [the synthetic inventory](../../examples/roofs.geojson).

```sh
bdsolar site --lat 23.8103 --lon 90.4125 --footprints examples/roofs.geojson
```

| Latitude | Longitude | Candidates |
| ---: | ---: | --- |
| 23.8103 | 90.4124 | A |
| 23.8103 | 90.4125 | A, B (shared edge) |
| 23.8103 | 90.4126 | B |
| 23.0000 | 90.0000 | None |

Invalid footprint data raises ValueError with a one-based feature position
or building ID where available. The site CLI writes one invalid_input JSON
diagnostic to stderr and exits 2. Failure to load Shapely for a nonempty
validly structured inventory yields dependency JSON and exit 3. Both
leave stdout empty. A query without an inventory or with an empty collection
requires no geometry engine. Run `python -m pytest -q tests/test_building_footprints.py`
to check these behaviours offline.

## Scientific limits

Range checks cannot identify reversed axes or an incorrect CRS when
numbers fall within both bounds. Verify source metadata, coordinate order
and alignment against known control points. Selection is planar in the
supplied longitude/latitude coordinates without geodesic or antimeridian
handling. Boundary results depend on coordinate precision. The service
scans the whole inventory and does not verify completeness or ownership.

A footprint alone establishes neither usable rooftop area nor roof slope,
structural capacity, shading or installation suitability. Selection does
not change the reference PV simulation or size a system. Site-specific
measurements and professional assessment are separate requirements.
