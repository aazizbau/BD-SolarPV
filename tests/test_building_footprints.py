"""Local GeoJSON validation and boundary-inclusive footprint selection."""

from importlib.util import find_spec
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from bdsolar import assess_site
from bdsolar.cli import main
from bdsolar.geo import candidates


ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/roofs.geojson"
GIS = pytest.mark.skipif(find_spec("shapely") is None, reason="requires Shapely")
ARGS = ["site", "--lat", "1", "--lon", "1", "--footprints"]


def box(x=0, y=0, size=2):
    return [[x, y], [x + size, y], [x + size, y + size], [x, y + size], [x, y]]


def feature(key="A", coordinates=None, kind="Polygon"):
    return {"type": "Feature", "id": key, "properties": {},
            "geometry": {"type": kind, "coordinates": [box()] if coordinates is None else coordinates}}


def write(tmp_path, obj):
    path = tmp_path / "inventory.geojson"
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf8")
    return path


def inventory(tmp_path, *features):
    return write(tmp_path, {"type": "FeatureCollection", "features": features})


def cli(path, *, missing=False):
    code = "import runpy,sys; "
    if missing:
        code += "sys.modules['shapely'] = None; "
    code += "runpy.run_module('bdsolar', run_name='__main__')"
    return subprocess.run(
        [sys.executable, "-c", code, *ARGS, str(path)], capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, timeout=90,
    )


@pytest.mark.parametrize("key", [None, "", "   ", False, True, " A", "A ", 1.5, [], {}])
def test_invalid_id(tmp_path, key):
    with pytest.raises(ValueError, match="feature 1"):
        candidates(1, 1, inventory(tmp_path, feature(key)))


def test_missing_id(tmp_path):
    item = feature()
    del item["id"]
    with pytest.raises(ValueError, match="feature 1"):
        candidates(1, 1, inventory(tmp_path, item))


@pytest.mark.parametrize("item", [
    pytest.param(feature(kind="bad"), id="unknown"),
    pytest.param(feature(coordinates=[1, 1], kind="Point"), id="point"),
    pytest.param(feature(coordinates=[box(500000, 2000000)]), id="projected"),
    pytest.param(feature(coordinates=[box(0, 89)]), id="latitude"),
    pytest.param(feature(coordinates=[box()[:-1]]), id="unclosed"),
])
def test_reject_geometry(tmp_path, item):
    with pytest.raises(ValueError):
        candidates(1, 1, inventory(tmp_path, item))


@pytest.mark.parametrize("document", [{}, {"type": "FeatureCollection"},
                                     {"type": "FeatureCollection", "features": None}])
def test_malformed_root(tmp_path, document):
    with pytest.raises(ValueError):
        candidates(1, 1, write(tmp_path, document))


def test_broken_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text('{"type":', encoding="utf8")
    with pytest.raises(ValueError):
        candidates(1, 1, path)


def test_cli_unknown_geometry(tmp_path):
    result = cli(inventory(tmp_path, feature(kind="bad")))
    assert result.returncode == 2, result.stderr
    assert result.stdout == "" and "Traceback" not in result.stderr
    assert json.loads(result.stderr)["error"] == "invalid_input"


@pytest.mark.parametrize("axis", [0, 1])
@pytest.mark.parametrize("bad", [False, True, np.bool_(True), None, "1", [], 1j,
                                 np.nan, np.inf, -np.inf, 10**400])
def test_bad_query(axis, bad):
    point = [1, 1]
    point[axis] = bad
    with pytest.raises(ValueError):
        assess_site(*point)
    with pytest.raises(ValueError):
        candidates(*point, DEMO)


@pytest.mark.parametrize("point", [(90.01, 0), (-90.01, 0), (0, 180.01), (0, -180.01)])
def test_query_bounds(point):
    with pytest.raises(ValueError):
        assess_site(*point)
    with pytest.raises(ValueError):
        candidates(*point, DEMO)


@pytest.mark.parametrize("point", [(-90, -180), (90, 180), (0, 0)])
def test_empty_inventory(tmp_path, point):
    path = inventory(tmp_path)
    assert candidates(*point, path) == []
    site = assess_site(*point, footprints=path)
    assert "No matching footprint. Resource only." in site.warnings


@pytest.mark.parametrize("pair", [("A", "A"), ("A", "a"), (1, "1"), ("É", "E\u0301")])
def test_duplicate_ids(tmp_path, pair):
    path = inventory(tmp_path, feature(pair[0]), feature(pair[1], [box(10, 10)]))
    with pytest.raises(ValueError, match="feature 2.*Duplicate"):
        candidates(1, 1, path)


@pytest.mark.parametrize("item", [
    None, [], {}, {**feature(), "type": "Polygon"}, {**feature(), "crs": None},
    {**feature(), "properties": []}, {**feature(), "geometry": None},
    {**feature(), "geometry": {}}, {**feature(), "geometry": []},
    {**feature(), "geometry": {**feature()["geometry"], "crs": {}}},
    feature(coordinates=[]), feature(coordinates=[[]]), feature(coordinates=box()),
    feature(coordinates=[box()[:3]]), feature(coordinates=[[[0, 0]]] * 4),
    feature(coordinates=[[[0, 0]] * 4]), feature(coordinates=[box(), box()[:-1]]),
    feature(coordinates=[[box()], []], kind="MultiPolygon"),
    feature(coordinates=[[box()], [box(180, 10)]], kind="MultiPolygon"),
    feature(coordinates=[box(), box(-181, 0)]),
    feature(coordinates=[box(), box(0, -91)]),
])
def test_bad_nested_feature(tmp_path, item):
    path = inventory(tmp_path, feature("valid"), item)
    with pytest.raises(ValueError, match="feature 2"):
        assess_site(1, 1, footprints=path)


@pytest.mark.parametrize("obj", [
    None, [], {"type": "Polygon", "features": []},
    {"type": "FeatureCollection", "features": {}},
    {"type": "FeatureCollection", "features": [], "crs": "EPSG:4326"},
])
def test_bad_collection(tmp_path, obj):
    with pytest.raises(ValueError):
        candidates(1, 1, write(tmp_path, obj))


@pytest.mark.parametrize("position", [
    [False, 1], [1, True], [np.nan, 1], [np.inf, 1], [1, -np.inf],
    ["0", 1], [None, 1], [1], [], None, {}, [[1], 0], [1, 0, 3, 4],
    [1, 0, 3], [-181, 1], [1, -91],
])
def test_bad_position(tmp_path, position):
    ring = box()
    ring[1] = position
    with pytest.raises(ValueError):
        candidates(1, 1, inventory(tmp_path, feature(coordinates=[ring])))


@GIS
@pytest.mark.parametrize("point,ids", [
    ((23.8103, 90.4124), ["A"]), ((23.8103, 90.4125), ["A", "B"]),
    ((23.8103, 90.4126), ["B"]), ((23, 90), []),
])
def test_demo(point, ids):
    site = assess_site(*point, footprints=DEMO)
    assert candidates(*point, DEMO) == site.candidates == ids
    warning = "Multiple footprints match. Select a roof explicitly."
    assert (warning in site.warnings) == (len(ids) > 1)


@GIS
def test_overlaps_and_unicode(tmp_path, capsys):
    keys = ["ঢাকা", 1, "01", "Z", "03"]
    path = inventory(tmp_path, *(feature(k) for k in keys))
    expected = ["01", "03", "1", "Z", "ঢাকা"]
    assert candidates(1, 1, path) == expected
    assert main([*ARGS, str(path)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["candidates"] == expected
    assert "Multiple footprints match. Select a roof explicitly." in output["warnings"]


@GIS
@pytest.mark.parametrize("lat,lon,match", [
    (2, 21, True), (21, 2, False), (0, 20, True), (0, 23, True),
    (3, 23, False), (3, 22, True), (6, 26, True), (8, 28, False),
])
def test_hole_and_lon_lat_order(tmp_path, lat, lon, match):
    path = inventory(tmp_path, feature(coordinates=[box(20, 0, 6), box(22, 2)]))
    assert candidates(lat, lon, path) == (["A"] if match else [])


@GIS
def test_multipolygon(tmp_path):
    path = inventory(tmp_path, feature("M", [[box()], [box(10, 20)]], "MultiPolygon"))
    assert candidates(1, 1, path) == ["M"]
    assert candidates(21, 11, path) == ["M"]
    assert candidates(10, 5, path) == []


@GIS
def test_global_bounds_and_height(tmp_path):
    path = inventory(tmp_path, feature(coordinates=[[[x, y, 5] for x, y in box(-180, -90)]]))
    assert candidates(-90, -180, path) == ["A"]


@GIS
@pytest.mark.parametrize("item", [
    feature(coordinates=[[[0, 0], [2, 2], [0, 2], [2, 0], [0, 0]]]),
    feature(coordinates=[[[0, 0], [1, 1], [2, 2], [0, 0]]]),
    feature(coordinates=[box(), box(10, 10)]),
    feature(coordinates=[[box()], [box(1, 1)]], kind="MultiPolygon"),
])
def test_bad_topology(tmp_path, item):
    with pytest.raises(ValueError, match="footprint 'A'"):
        candidates(1, 1, inventory(tmp_path, item))


@GIS
def test_geos_exception(monkeypatch, capsys):
    import shapely.geometry
    from shapely.errors import GEOSException

    def fail(geometry):
        raise GEOSException("geometry failure")

    monkeypatch.setattr(shapely.geometry, "shape", fail)
    assert main([*ARGS, str(DEMO)]) == 2
    out, err = capsys.readouterr()
    assert not out and json.loads(err)["error"] == "invalid_input"
    assert "footprint 'A'" in err


def test_missing_dependency():
    result = cli(DEMO, missing=True)
    assert result.returncode == 3 and not result.stdout and "Traceback" not in result.stderr
    error = json.loads(result.stderr)
    assert error["error"] == "dependency" and "bd-solarpv[geo]" in error["message"]


def test_unexpected_runtime(monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("unrelated failure")

    monkeypatch.setattr("bdsolar.cli.assess_site", fail)
    with pytest.raises(RuntimeError, match="unrelated failure"):
        main([*ARGS, str(DEMO)])


def test_malformed_json_subprocess(tmp_path):
    path = tmp_path / "broken.geojson"
    path.write_bytes(b'{"features": [')
    result = cli(path)
    assert result.returncode == 2 and result.stdout == "" and "Traceback" not in result.stderr
    assert json.loads(result.stderr)["error"] == "invalid_input"


@pytest.mark.parametrize("token", ["True", "NaN", "inf", "91", "wrong"])
def test_invalid_cli_query(token, capsys):
    assert main(["site", "--lat", token, "--lon", "1", "--footprints", str(DEMO)]) == 2
    out, err = capsys.readouterr()
    assert not out and json.loads(err)["error"] == "invalid_input"
