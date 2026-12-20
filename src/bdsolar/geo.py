"""Point queries against a caller-supplied WGS84 pilot inventory."""

import json
from pathlib import Path


def candidates(lat: float, lon: float, path: str | Path) -> list[str]:
    try:
        from shapely.geometry import Point, shape
    except ImportError as exc:
        raise RuntimeError("Install bd-solarpv[geo] for footprint queries") from exc
    inventory = json.loads(Path(path).read_text("utf8"))
    if not isinstance(inventory, dict) or inventory.get("type") != "FeatureCollection" or "crs" in inventory:
        raise ValueError("Supply a WGS84 GeoJSON FeatureCollection without a CRS override")
    point = Point(lon, lat)
    seen, found = set(), []
    for feature in inventory["features"]:
        if not isinstance(feature, dict) or not isinstance(feature.get("geometry"), dict):
            raise ValueError("Missing footprint geometry")
        key = str(feature["id"])
        polygon = shape(feature["geometry"])
        if key in seen or polygon.geom_type not in {"Polygon", "MultiPolygon"}:
            raise ValueError("Expected unique polygon IDs")
        if polygon.is_empty or not polygon.is_valid:
            raise ValueError(f"Invalid footprint {key}")
        seen.add(key)
        if polygon.covers(point):
            found.append(key)
    return sorted(found)
