import hashlib
import json
import os
from pathlib import Path
import shutil

import pytest

import bdsolar
from bdsolar import cache_scenario, load_scenario, simulate
from bdsolar.cli import main

DEMO = Path(__file__).resolve().parents[1] / "examples" / "dhaka.json"


def test_modified_json(tmp_path):
    path = cache_scenario(DEMO, tmp_path)
    data = json.loads(path.read_bytes())
    data["system"]["capacity_kwp"] = 10
    path.write_text(json.dumps(data))
    assert simulate(path).provenance["inputs"]["system"]["capacity_kwp"] == 10
    with pytest.raises(ValueError, match="SHA-256"):
        bdsolar.load_snapshot(path)


@pytest.mark.parametrize("suffix", [".csv", ".json"])
def test_partial_write(tmp_path, monkeypatch, suffix):
    original = Path.open

    def interrupt(path, mode="r", *args, **kwargs):
        if mode == "xb" and path.suffix == suffix:
            with original(path, mode) as out:
                out.write(b"partial")
            raise OSError("interrupted")
        return original(path, mode, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", interrupt)
        with pytest.raises(OSError, match="interrupted"):
            cache_scenario(DEMO, tmp_path)
    leftovers = list(tmp_path.glob("*" + suffix))
    cache_scenario(DEMO, tmp_path)
    assert not leftovers
    assert len(list(tmp_path.iterdir())) == 2


def named(folder, blob):
    path = folder / (hashlib.sha256(blob).hexdigest() + ".json")
    path.write_bytes(blob)
    return path


def test_relocate(tmp_path, capsys):
    source = tmp_path / "source"
    source.mkdir()
    for name in ("dhaka.json", "demo.csv"):
        shutil.copy(DEMO.parent / name, source)
    original = simulate(source / DEMO.name)
    folder = tmp_path / "cache"
    assert main(["cache", str(source / DEMO.name), "--out", str(folder)]) == 0
    path = Path(json.loads(capsys.readouterr().out)["project"])
    for entry in folder.iterdir():
        assert entry.stem == hashlib.sha256(entry.read_bytes()).hexdigest()
    shutil.rmtree(source)
    moved = folder.rename(tmp_path / "moved") / path.name
    replay = simulate(bdsolar.load_snapshot(moved))
    assert replay.summary == original.summary
    assert replay.summary["ac_kwh"] == pytest.approx(6.349994912917744, abs=1e-12, rel=0)
    assert replay.intervals.equals(original.intervals)
    for key in ("weather_sha256", "irradiance_qc", "assumptions", "start_utc", "end_utc"):
        assert replay.provenance[key] == original.provenance[key]
    assert replay.provenance["snapshot_sha256"] == moved.stem
    assert str(tmp_path) not in str(replay.provenance)
    assert main(["run", str(moved), "--snapshot", "--offline"]) == 0
    assert json.loads(capsys.readouterr().out) == replay.summary


def test_reuse(tmp_path):
    keep = tmp_path / "notes"
    keep.write_bytes(b"keep")
    first = cache_scenario(DEMO, tmp_path)
    entries = {p: p.stat().st_ino for p in tmp_path.iterdir()}
    assert cache_scenario(DEMO, tmp_path) == first
    project = load_scenario(DEMO)
    project.inputs["system"]["capacity_kwp"] = 10
    assert cache_scenario(project, tmp_path) != first
    assert len(list(tmp_path.glob("*.csv"))) == 1
    csv = tmp_path / "other.txt"
    csv.write_bytes((DEMO.parent / "demo.csv").read_bytes().replace(b",740,", b",741,"))
    project.inputs["weather"]["file"] = str(csv)
    cache_scenario(project, tmp_path)
    assert len(list(tmp_path.glob("*.csv"))) == 2
    assert all(p.stat().st_ino == inode for p, inode in entries.items())
    assert keep.read_bytes() == b"keep"


@pytest.mark.parametrize("suffix", [".json", ".csv"])
@pytest.mark.parametrize("damage", ["delete", "modify", "symlink"])
def test_damage(tmp_path, capsys, suffix, damage):
    path = cache_scenario(DEMO, tmp_path)
    snapshot = bdsolar.load_snapshot(path)
    target = next(tmp_path.glob("*" + suffix))
    if damage == "delete":
        target.unlink()
    elif damage == "modify":
        target.write_bytes(b"broken")
        with pytest.raises(ValueError, match="mismatch"):
            cache_scenario(DEMO, tmp_path)
        assert target.read_bytes() == b"broken"
    else:
        other = target.rename(tmp_path / "external")
        try:
            target.symlink_to(other)
        except OSError as exc:
            pytest.skip(str(exc))
    with pytest.raises(ValueError):
        simulate(snapshot)
    assert main(["run", str(path), "--snapshot", "--out", str(tmp_path / "out")]) == 2
    output = capsys.readouterr()
    assert not output.out and json.loads(output.err)["error"] == "invalid_input"
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("name", ["../weather.csv", r"..\weather.csv", "/weather.csv",
                                  r"C:\weather.csv", "0" * 64 + ".csv", "./demo.csv"])
def test_weather_name(tmp_path, name):
    path = cache_scenario(DEMO, tmp_path)
    data = json.loads(path.read_bytes())
    data["weather"]["file"] = name
    with pytest.raises(ValueError, match="adjacent"):
        bdsolar.load_snapshot(named(tmp_path, json.dumps(data).encode()))


@pytest.mark.parametrize("blob", [b"{", b"[]", b"{}", b'{"a":1,"a":2}', b"\xff"])
def test_invalid_structure(tmp_path, blob):
    with pytest.raises(ValueError):
        bdsolar.load_snapshot(named(tmp_path, blob))


def test_editable(tmp_path):
    path = cache_scenario(DEMO, tmp_path)
    snapshot = bdsolar.load_snapshot(path)
    snapshot.inputs["system"]["capacity_kwp"] = 10
    with pytest.raises(ValueError, match="memory"):
        simulate(snapshot)
    for name in ("edit.json", "edit.yaml", "0" * 64 + ".json"):
        new = tmp_path / name
        new.write_text(json.dumps(snapshot.inputs))
        with pytest.raises(ValueError):
            bdsolar.load_snapshot(new)
        result = simulate(load_scenario(new))
        assert "snapshot_sha256" not in result.provenance
        assert result.provenance["inputs"]["system"]["capacity_kwp"] == 10


@pytest.mark.parametrize("suffix", [".csv", ".json"])
def test_publish_retry(tmp_path, monkeypatch, suffix):
    link = os.link

    def fail(src, dst):
        if dst.suffix == suffix:
            raise PermissionError("blocked")
        link(src, dst)

    with monkeypatch.context() as patch:
        patch.setattr(os, "link", fail)
        with pytest.raises(PermissionError):
            cache_scenario(DEMO, tmp_path)
    assert all(p.suffix == ".csv" and p.stem == hashlib.sha256(p.read_bytes()).hexdigest()
               for p in tmp_path.iterdir())
    bdsolar.load_snapshot(cache_scenario(DEMO, tmp_path))


@pytest.mark.parametrize("name", ["dhaka.json", "demo.csv"])
def test_changed_source(tmp_path, monkeypatch, name):
    for item in ("dhaka.json", "demo.csv"):
        shutil.copy(DEMO.parent / item, tmp_path)
    original = bdsolar.cache.load_snapshot

    def change(stage):
        snapshot = original(stage)
        (tmp_path / name).write_bytes(b"changed")
        return snapshot

    monkeypatch.setattr(bdsolar.cache, "load_snapshot", change)
    folder = tmp_path / "cache"
    with pytest.raises(ValueError, match="changed"):
        cache_scenario(tmp_path / DEMO.name, folder)
    assert not list(folder.iterdir())
