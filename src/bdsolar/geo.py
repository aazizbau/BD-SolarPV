"""Point queries against a caller-supplied WGS84 pilot inventory."""

from decimal import Decimal
import json
import math
from numbers import Real
from pathlib import Path
from unicodedata import normalize


class FootprintDependencyError(RuntimeError):
    """The optional spatial engine could not be loaded."""


def _coordinate(value, name, limit=None):
    message = f"Expected finite numeric {name}"
    if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
        raise ValueError(message)
    if isinstance(value, Decimal) and not value.is_finite():
        raise ValueError(message)
    if limit is not None and not -limit <= value <= limit:
        raise ValueError(f"Expected {name} between {-limit} and {limit}")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(message) from exc
    if not math.isfinite(number):
        raise ValueError(message)
    return number


def _query(lat, lon):
    return _coordinate(lat, "latitude", 90), _coordinate(lon, "longitude", 180)


def _identifier(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError("Expected a string or integer building ID")
    key = str(value)
    if not key or key != key.strip() or not key.isprintable():
        raise ValueError("Expected a non-empty, unpadded building ID")
    return key


def _parts(value, name):
    if not isinstance(value, list) or not value:
        raise ValueError(f"Expected a non-empty {name} array")
    return value


def _validate_geometry(geometry):
    if not isinstance(geometry, dict) or "crs" in geometry:
        raise ValueError("Expected a geometry object without a CRS override")
    kind = geometry.get("type")
    if kind not in ("Polygon", "MultiPolygon"):
        raise ValueError("Expected Polygon or MultiPolygon")
    coordinates = _parts(geometry.get("coordinates"), "coordinates")
    polygons = [coordinates] if kind == "Polygon" else coordinates
    dimensions = None
    for polygon in polygons:
        for ring in _parts(polygon, "polygon"):
            if not isinstance(ring, list) or len(ring) < 4:
                raise ValueError("A ring requires at least four positions")
            for position in ring:
                if not isinstance(position, list) or len(position) not in (2, 3):
                    raise ValueError("Expected [longitude, latitude] with optional height")
                if dimensions is None:
                    dimensions = len(position)
                if len(position) != dimensions:
                    raise ValueError("Inconsistent coordinate dimensions")
                _coordinate(position[0], "longitude", 180)
                _coordinate(position[1], "latitude", 90)
                if dimensions == 3:
                    _coordinate(position[2], "height")
            if ring[0] != ring[-1]:
                raise ValueError("Ring must be explicitly closed")
            if len({tuple(point[:2]) for point in ring}) < 3:
                raise ValueError("Ring requires three distinct horizontal positions")


def _reject_constant(token):
    raise ValueError(f"Invalid GeoJSON number {token}")


def _footprints(path):
    try:
        inventory = json.loads(Path(path).read_text("utf-8-sig"), parse_constant=_reject_constant)
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError) as exc:
        raise ValueError(f"Malformed footprint GeoJSON: {exc}") from exc
    if (not isinstance(inventory, dict) or inventory.get("type") != "FeatureCollection"
            or "crs" in inventory or not isinstance(inventory.get("features"), list)):
        raise ValueError("Supply a WGS84 FeatureCollection with a features array and no CRS override")
    seen = set()
    for index, item in enumerate(inventory["features"], 1):
        try:
            if not isinstance(item, dict) or item.get("type") != "Feature" or "crs" in item:
                raise ValueError("Expected a Feature without a CRS override")
            key = _identifier(item.get("id"))
            canonical = normalize("NFC", key.casefold())
            if canonical in seen:
                raise ValueError(f"Duplicate building ID {key!r}")
            seen.add(canonical)
            if "properties" not in item or not isinstance(item["properties"], (dict, type(None))):
                raise ValueError("Feature properties must be an object or null")
            _validate_geometry(item.get("geometry"))
        except ValueError as exc:
            raise ValueError(f"Invalid footprint feature {index}: {exc}") from exc
        yield key, item["geometry"]


def candidates(lat: float, lon: float, path: str | Path) -> list[str]:
    """Return all IDs covering the query, including polygon boundaries."""
    lat, lon = _query(lat, lon)
    footprints = list(_footprints(path))
    if not footprints:
        return []
    try:
        from shapely.errors import ShapelyError
        from shapely.geometry import Point, shape
    except (ImportError, OSError) as exc:
        raise FootprintDependencyError("Install bd-solarpv[geo] for footprint queries") from exc

    try:
        point = Point(lon, lat)
    except (ShapelyError, ValueError) as exc:
        raise ValueError(f"Invalid geographic query point: {exc}") from exc
    found = []
    for key, geometry in footprints:
        try:
            polygon = shape(geometry)
            if polygon.is_empty or not polygon.is_valid or polygon.area <= 0:
                raise ValueError("Empty, degenerate or invalid polygon topology")
            if polygon.covers(point):
                found.append(key)
        except (ShapelyError, ValueError) as exc:
            raise ValueError(f"Invalid footprint {key!r}: {exc}") from exc
    return sorted(found)
