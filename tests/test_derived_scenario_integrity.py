"""Only editable projects may be used to derive new scenarios."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml

from bdsolar import api, assess_site, cache_scenario, load_scenario, load_snapshot, simulate, sweep
from bdsolar.exports import verify_export


DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"
REPLAY_ONLY = "Verified snapshots.*replay.*editable project"


@pytest.fixture
def pair(tmp_path):
    path = cache_scenario(DEMO, tmp_path / "cache")
    return path, load_snapshot(path)


def files(path):
    return {p.name: p.read_bytes() for p in path.parent.iterdir()}


def derive(project, operation):
    if operation == "site":
        site = project.inputs["site"]
        return assess_site(site["lat"], site["lon"], data=project)
    return sweep(project, operation)


@pytest.mark.parametrize("operation", [[23], [35], [0, 23, 35], [], "site"])
def test_verified_replay_only(pair, operation):
    path, snapshot = pair
    before = deepcopy(snapshot.inputs), files(path)
    with pytest.raises(ValueError, match=REPLAY_ONLY):
        derive(snapshot, operation)
    assert (snapshot.inputs, files(path)) == before


@pytest.mark.parametrize("operation", [[23], "site"])
@pytest.mark.parametrize("group,key,value", [
    ("system", "capacity_kwp", 10),
    ("system", "tilt_deg", 35),
    ("site", "lat", 24),
    ("site", "lon", 91),
])
def test_edited_snapshot(pair, operation, group, key, value):
    path, snapshot = pair
    snapshot.inputs[group][key] = value
    before = deepcopy(snapshot.inputs), files(path)
    with pytest.raises(ValueError, match=REPLAY_ONLY):
        derive(snapshot, operation)
    assert (snapshot.inputs, files(path)) == before


@pytest.mark.parametrize("operation", [[23], "site"])
@pytest.mark.parametrize("target", ["json", "csv"])
@pytest.mark.parametrize("damage", ["delete", "modify"])
def test_reject_before_derivation_even_if_files_changed(pair, monkeypatch, operation, target, damage):
    path, snapshot = pair
    file = path if target == "json" else path.parent / snapshot.inputs["weather"]["file"]
    if damage == "delete":
        file.unlink()
    else:
        file.write_bytes(file.read_bytes() + b"\n")
    before = deepcopy(snapshot.inputs), files(path)

    def unexpected(*args, **kwargs):
        pytest.fail("Verified input reached scenario derivation or PV production")

    monkeypatch.setattr(api, "replace", unexpected)
    monkeypatch.setattr(api, "production", unexpected)
    with pytest.raises(ValueError, match=REPLAY_ONLY):
        derive(snapshot, operation)
    assert (snapshot.inputs, files(path)) == before


@pytest.mark.parametrize("operation", [[23], [], "site"])
@pytest.mark.parametrize("field,value,diagnostic", [
    ("capacity_kwp", 1e306, "rated DC power"),
    ("dc_ac_ratio", 1e-320, "AC rating"),
    ("tilt_deg", 91, "tilt_deg"),
])
def test_validate_before_restriction(pair, operation, field, value, diagnostic):
    _, snapshot = pair
    snapshot.inputs["system"][field] = value
    with pytest.raises(ValueError, match=diagnostic):
        derive(snapshot, operation)


@pytest.mark.parametrize("kind", ["scenario", "json", "yaml", "hash", "explicit"])
def test_editable_projects(tmp_path, pair, kind):
    path, snapshot = pair
    before = files(path)
    source = DEMO
    if kind == "scenario":
        source = load_scenario(DEMO)
    elif kind == "explicit":
        source = load_scenario(path)
    elif kind == "hash":
        source = tmp_path / ("a" * 64 + ".json")
        shutil.copyfile(DEMO, source)
        shutil.copyfile(DEMO.with_name("demo.csv"), tmp_path / "demo.csv")
    elif kind == "yaml":
        source = tmp_path / "project.yaml"
        source.write_text(yaml.safe_dump(load_scenario(DEMO).inputs), encoding="utf8")
        shutil.copyfile(DEMO.with_name("demo.csv"), tmp_path / "demo.csv")

    project = load_scenario(source)
    original = deepcopy(project.inputs)
    tilts = [0, 23, 35]
    results = sweep(source, tilts)
    assert len(results) == len(tilts)
    for tilt, row in zip(tilts, results):
        individual = deepcopy(project)
        individual.inputs["system"]["tilt_deg"] = tilt
        assert row == {"tilt_deg": tilt, **simulate(individual).summary}
    assert sweep(source, []) == []
    site = original["site"]
    assessment = assess_site(site["lat"], site["lon"], data=source)
    assert assessment.reference_yield == pytest.approx(
        1.2699989825835487, abs=1e-12, rel=0
    )
    assert project.inputs == original
    assert files(path) == before
    assert snapshot.inputs == load_snapshot(path).inputs


def test_verified_replay_and_export(pair, tmp_path):
    path, snapshot = pair
    before = deepcopy(snapshot.inputs), files(path)
    result = simulate(snapshot, offline=True)
    assert result.provenance["snapshot_sha256"] == path.stem
    assert result.summary == simulate(DEMO).summary
    assert result.summary["ac_kwh"] == pytest.approx(6.349994912917744, abs=1e-12, rel=0)
    assert result.summary["yield_kwh_per_kwp"] == pytest.approx(1.2699989825835487, abs=1e-12, rel=0)
    out = tmp_path / "export"
    result.export(out)
    verify_export(out)
    assert (snapshot.inputs, files(path)) == before


def test_cli_replay_and_editable_sweep(pair):
    path, snapshot = pair
    before = files(path)

    def cli(*args):
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "bdsolar", *args], text=True, capture_output=True
        )
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)

    assert cli("run", str(path), "--snapshot", "--offline") == simulate(snapshot).summary
    assert cli("sweep", str(DEMO), "--tilts", "0", "23") == sweep(DEMO, [0, 23])
    assert files(path) == before
