"""Reject ambiguous declarations before normalization or publication."""

import hashlib
import json
from pathlib import Path
import shutil

import pytest
import yaml

from bdsolar import (Scenario, api, assess_site, cache_scenario, load_scenario,
                     load_snapshot, simulate, sweep)
from bdsolar.cli import main
from bdsolar.schemas import migrate_course

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/dhaka.json"
TEXT = DEMO.read_text("utf8")
SUFFIXES = [".json", ".yaml", ".yml"]
KEYS = ("system site weather rates schema_version capacity_kwp dc_ac_ratio tilt_deg "
        "file dataset import_bdt_kwh export_bdt_kwh").split()


def project(folder, suffix, text):
    shutil.copyfile(DEMO.with_name("demo.csv"), folder / "demo.csv")
    path = folder / ("project" + suffix)
    path.write_text(text, encoding="utf8")
    return path


def ambiguous(first=5, last=10):
    return TEXT.replace('"capacity_kwp": 5',
                        f'"capacity_kwp": {first}, "capacity_kwp": {last}')


@pytest.mark.parametrize("suffix", SUFFIXES)
@pytest.mark.parametrize("first,last", [(5, 10), (10, 5)])
def test_capacity_order(tmp_path, suffix, first, last):
    path = project(tmp_path, suffix, ambiguous(first, last))
    with pytest.raises(ValueError, match="Duplicate.*capacity_kwp"):
        simulate(path)


@pytest.mark.parametrize("suffix", SUFFIXES)
@pytest.mark.parametrize("key", KEYS)
def test_identical_duplicate(tmp_path, suffix, key):
    data = json.loads(TEXT)
    value = next(obj[key] for obj in [data, *data.values()]
                 if isinstance(obj, dict) and key in obj)
    token = f'"{key}":'
    text = TEXT.replace(token, f"{token} {json.dumps(value)}, {token}", 1)
    with pytest.raises(ValueError, match=f"Duplicate.*{key}"):
        load_scenario(project(tmp_path, suffix, text))


@pytest.mark.parametrize("suffix", SUFFIXES)
def test_cache_rejected(tmp_path, suffix):
    path = project(tmp_path, suffix, ambiguous())
    folder = tmp_path / "cache"
    with pytest.raises(ValueError, match="Duplicate.*capacity_kwp"):
        cache_scenario(path, folder)
    assert not folder.exists()


@pytest.mark.parametrize("suffix", SUFFIXES)
@pytest.mark.parametrize("text", [
    r'{"capacity_kwp":5,"capacity_\u006bwp":10}',
    '{"items":[{"capacity_kwp":1,"capacity_kwp":1}]}',
])
def test_recursive_and_escaped(tmp_path, suffix, text):
    with pytest.raises(ValueError, match="Duplicate.*capacity_kwp"):
        load_scenario(project(tmp_path, suffix, text))


@pytest.mark.parametrize("text,key", [
    ('system:\n  capacity_kwp: 5\n  "capacity_kwp": 10', "capacity_kwp"),
    ('site: {}\nsite: {}', "site"),
    ("items:\n  - file: private-file\n    'file': private-file", "file"),
    ('weather: {dataset: secret, "dataset": secret}', "dataset"),
])
def test_yaml_locations(tmp_path, text, key):
    with pytest.raises(ValueError, match=f"Duplicate.*{key}.*line .*column") as error:
        load_scenario(project(tmp_path, ".yaml", text))
    assert "private-file" not in str(error.value)
    assert "secret" not in str(error.value)


@pytest.mark.parametrize("text", [
    "system: {<<: {capacity_kwp: 5}, capacity_kwp: 10}",
    "site: &x {lat: 23}\nsystem:\n  <<: *x",
    "site: &a [*a]",
    "system: &s {system: *s}",
    "site: &a {lat: 23}\nsystem: *a",
    "site: *missing", "site: !!python/object:builtins.dict {}",
    "site: !!set {a: null}", "site: 2020-01-01", "site: [",
    "site: !!int secret", "site: !!bool secret", "site: !!float secret",
    "site: 1\n---\nsite: 2", "true: secret", "1: secret", "null: secret",
    "yes: secret", "? [a,b]\n: secret", "? {a: b}\n: secret",
])
def test_unsupported_yaml(tmp_path, text):
    with pytest.raises(ValueError, match="YAML") as error:
        load_scenario(project(tmp_path, ".yml", text))
    assert "secret" not in str(error.value)


def test_scalar_alias_and_loader_isolation(tmp_path):
    text = yaml.safe_dump(json.loads(TEXT), sort_keys=False)
    text = text.replace("capacity_kwp: 5", "capacity_kwp: &kw 5")
    text = text.replace("export_bdt_kwh: 3", "export_bdt_kwh: *kw")
    path = project(tmp_path, ".yaml", text)
    assert load_scenario(path).inputs["rates"]["export_bdt_kwh"] == 5
    assert yaml.safe_load("key: 1\nkey: 2") == {"key": 2}


def test_duplicate_snapshot_with_matching_hash(tmp_path):
    cached = cache_scenario(DEMO, tmp_path)
    payload = cached.read_bytes().replace(b'"capacity_kwp": 5',
                                          b'"capacity_kwp": 5, "capacity_kwp": 10')
    path = tmp_path / (hashlib.sha256(payload).hexdigest() + ".json")
    path.write_bytes(payload)
    with pytest.raises(ValueError, match="Duplicate.*capacity_kwp"):
        load_snapshot(path)


@pytest.mark.parametrize("suffix", SUFFIXES)
def test_no_new_export(tmp_path, capsys, suffix):
    path = project(tmp_path, suffix, ambiguous())
    out = tmp_path / "new"
    assert main(["run", str(path), "--out", str(out)]) == 2
    assert not out.exists()
    assert json.loads(capsys.readouterr().err)["error"] == "invalid_input"


@pytest.mark.parametrize("suffix", SUFFIXES)
def test_valid_edit_and_snapshot(tmp_path, suffix):
    text = TEXT if suffix == ".json" else yaml.safe_dump(json.loads(TEXT))
    path = project(tmp_path, suffix, text)
    loaded = load_scenario(path)
    result = simulate(loaded)
    assert result.summary == simulate(DEMO).summary
    assert result.summary == simulate(Scenario(json.loads(TEXT), tmp_path)).summary
    cached = cache_scenario(path, tmp_path / "cache")
    assert simulate(load_snapshot(cached)).summary == result.summary
    loaded.inputs["system"]["capacity_kwp"] = 10
    assert simulate(loaded).summary["ac_kwh"] > result.summary["ac_kwh"]


@pytest.mark.parametrize("call", [
    lambda p: simulate(p),
    lambda p: sweep(p, [10, 23]),
    lambda p: assess_site(23.8103, 90.4125, data=p),
])
def test_before_production(tmp_path, monkeypatch, call):
    path = project(tmp_path, ".json", ambiguous())
    monkeypatch.setattr(api, "production", lambda *args: pytest.fail("PV called"))
    with pytest.raises(ValueError, match="Duplicate.*capacity_kwp"):
        call(path)


def test_course_migration(tmp_path):
    source = tmp_path / "course.yaml"
    text = (ROOT / "configs/simulation.yaml").read_text("utf8")
    source.write_text(text.replace("array:", "array:\n  capacity_kwp: 10"))
    with pytest.raises(ValueError, match="Duplicate.*capacity_kwp"):
        migrate_course(source, json.loads(TEXT)["weather"], loss_fraction=.14, dc_ac_ratio=1.2)


@pytest.mark.parametrize("suffix", SUFFIXES)
@pytest.mark.parametrize("command", ["run", "cache", "site", "sweep"])
def test_cli_and_existing_outputs(tmp_path, capsys, command, suffix):
    path = project(tmp_path, suffix, TEXT)
    output = tmp_path / "results"
    cache = tmp_path / "cache"
    simulate(path).export(output)
    cache_scenario(path, cache)
    path.write_text(ambiguous())

    def files():
        return {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}

    before = files()
    args = {
        "run": [str(path), "--out", str(output)],
        "cache": [str(path), "--out", str(cache)],
        "site": ["--lat", "23.8103", "--lon", "90.4125", "--data", str(path)],
        "sweep": [str(path), "--tilts", "10", "23"],
    }
    assert main([command, *args[command]]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    error = json.loads(captured.err)
    assert error["error"] == "invalid_input"
    assert "capacity_kwp" in error["message"]
    assert files() == before


def test_desktop(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from bdsolar.ui import create_window

    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = create_window()
    try:
        window.run_project(str(project(tmp_path, ".json", ambiguous())))
        assert window.worker.wait(30000)
        app.processEvents()
        assert "capacity_kwp" in window.details.text()
        assert not window.save_button.isEnabled()
    finally:
        window.close()
