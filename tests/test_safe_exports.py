"""Export integrity tests using disposable copies of the synthetic project."""

import hashlib
import json
import os
from pathlib import Path
import shutil

import pandas as pd
import pytest

from bdsolar import load_scenario, simulate
from bdsolar import exports
from bdsolar.cli import main


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
DEMO = EXAMPLES / "dhaka.json"


def snapshot(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()}


def changed():
    project = load_scenario(DEMO)
    project.inputs["system"]["capacity_kwp"] = 8
    return simulate(project)


def inputs(folder, scenario="project.json", weather="weather.csv"):
    data = json.loads(DEMO.read_text(encoding="utf8"))
    data["weather"]["file"] = weather
    shutil.copyfile(EXAMPLES / "demo.csv", folder / weather)
    path = folder / scenario
    path.write_text(json.dumps(data), encoding="utf8")
    return path


def test_interrupted_after_csv(tmp_path, monkeypatch):
    simulate(DEMO).export(tmp_path)
    previous = snapshot(tmp_path)
    real_write = Path.write_text
    attempted = []

    def fail(path, *args, **kwargs):
        if path.name == "summary.json":
            attempted.append((path.parent / "intervals.csv").read_bytes())
            raise OSError("injected JSON write failure")
        return real_write(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", fail)
    with pytest.raises(OSError, match="injected"):
        changed().export(tmp_path)
    assert attempted and attempted[0] != previous["intervals.csv"]
    assert snapshot(tmp_path) == previous


def test_same_directory_inputs(tmp_path):
    path = inputs(tmp_path, "summary.json", "intervals.csv")
    previous = snapshot(tmp_path)
    try:
        with pytest.raises(ValueError, match="source"):
            simulate(path).export(tmp_path)
    finally:
        assert snapshot(tmp_path) == previous


NAMES = ("intervals.csv", "summary.json", "provenance.json", "export-manifest.json")


def test_repeated_and_replaced(tmp_path):
    (tmp_path / "keep.txt").write_bytes(b"untouched")
    result = simulate(DEMO)
    before = result.intervals.copy(deep=True)
    result.export(tmp_path)
    original = snapshot(tmp_path)
    marker = exports.verify_export(tmp_path)
    assert set(original) == {*NAMES, "keep.txt"}
    assert marker["sha256"] == {k: hashlib.sha256(original[k]).hexdigest() for k in NAMES[:3]}
    assert json.loads(original["summary.json"]) == result.summary
    assert json.loads(original["provenance.json"]) == result.provenance
    assert str(DEMO.parent) not in json.dumps(result.provenance)
    assert result.provenance["weather_sha256"] == hashlib.sha256((EXAMPLES / "demo.csv").read_bytes()).hexdigest()
    frame = pd.read_csv(tmp_path / "intervals.csv")
    for name in ("start", "end"):
        assert (pd.to_datetime(frame[name], utc=True) == before[name]).all()
    assert frame.irradiance_qc.tolist() == ["PASS"] * 3
    result.export(tmp_path)
    assert snapshot(tmp_path) == original
    pd.testing.assert_frame_equal(result.intervals, before)
    changed().export(tmp_path)
    assert exports.verify_export(tmp_path)["export_id"] != marker["export_id"]
    assert snapshot(tmp_path)["keep.txt"] == b"untouched"


def test_legacy_replacement(tmp_path):
    simulate(DEMO).export(tmp_path)
    (tmp_path / NAMES[-1]).unlink()
    with pytest.raises(ValueError, match="Incomplete"):
        exports.verify_export(tmp_path)
    changed().export(tmp_path)
    exports.verify_export(tmp_path)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("previous", [False, True])
def test_replace_failure(tmp_path, monkeypatch, name, previous):
    if previous:
        simulate(DEMO).export(tmp_path)
    original = snapshot(tmp_path)
    replace = os.replace

    def fail(source, target):
        if target == tmp_path / name:
            raise PermissionError(f"locked {name}")
        replace(source, target)

    monkeypatch.setattr(exports.os, "replace", fail)
    with pytest.raises(OSError, match="rolled back"):
        changed().export(tmp_path)
    assert snapshot(tmp_path) == original
    if previous:
        exports.verify_export(tmp_path)


def test_rollback_failure_keeps_complete_backup(tmp_path, monkeypatch):
    simulate(DEMO).export(tmp_path)
    original = snapshot(tmp_path)
    replace = os.replace
    calls = []

    def fail(source, target):
        calls.append(target)
        if len(calls) in (3, 4):
            raise OSError("injected failure")
        replace(source, target)

    monkeypatch.setattr(exports.os, "replace", fail)
    with pytest.raises(exports.ExportRecoveryError, match="Recovery failed") as error:
        changed().export(tmp_path)
    stage, = tmp_path.glob(".bdsolar-export-*")
    assert str(stage) in str(error.value)
    assert snapshot(stage / "previous") == original
    exports.verify_export(stage / "previous")
    with pytest.raises(ValueError, match="Inconsistent"):
        exports.verify_export(tmp_path)


def test_error_after_completed_rename(tmp_path, monkeypatch):
    simulate(DEMO).export(tmp_path)
    before = snapshot(tmp_path)
    replace = os.replace
    calls = []

    def late_error(source, target):
        replace(source, target)
        calls.append(target)
        if len(calls) == 2:
            raise OSError("late error")

    monkeypatch.setattr(exports.os, "replace", late_error)
    with pytest.raises(OSError, match="late error"):
        changed().export(tmp_path)
    assert snapshot(tmp_path) == before


def test_cli_replacement_failure(tmp_path, monkeypatch, capsys):
    changed().export(tmp_path)
    before = snapshot(tmp_path)
    replace = os.replace

    def fail(source, target):
        if target.name == "summary.json":
            raise PermissionError("locked summary")
        replace(source, target)

    monkeypatch.setattr(exports.os, "replace", fail)
    assert main(["run", str(DEMO), "--out", str(tmp_path)]) == 2
    out, err = capsys.readouterr()
    assert out == "" and "Traceback" not in err
    assert "locked summary" in json.loads(err)["message"]
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("name", NAMES)
def test_missing_file(tmp_path, name):
    simulate(DEMO).export(tmp_path)
    (tmp_path / name).unlink()
    with pytest.raises(ValueError, match="Incomplete"):
        exports.verify_export(tmp_path)


@pytest.mark.parametrize("name", NAMES)
def test_corrupt_file(tmp_path, name):
    simulate(DEMO).export(tmp_path)
    (tmp_path / name).write_bytes(b"{}")
    original = snapshot(tmp_path)
    with pytest.raises(ValueError):
        exports.verify_export(tmp_path)
    with pytest.raises(ValueError):
        changed().export(tmp_path)
    assert snapshot(tmp_path) == original


@pytest.mark.parametrize("fault", ["csv", "json", "staging", "backup", "truncated", "summary", "qc"])
def test_staging_failures(tmp_path, monkeypatch, fault):
    simulate(DEMO).export(tmp_path)
    original = snapshot(tmp_path)
    result = changed()

    def fail(*args, **kwargs):
        raise PermissionError("injected")

    if fault == "csv":
        monkeypatch.setattr(pd.DataFrame, "to_csv", fail)
    elif fault == "json":
        result.provenance["bad"] = object()
    elif fault == "staging":
        monkeypatch.setattr(exports.tempfile, "mkdtemp", fail)
    elif fault == "backup":
        monkeypatch.setattr(exports.shutil, "copyfile", fail)
    elif fault == "truncated":
        monkeypatch.setattr(pd.DataFrame, "to_csv", lambda self, path, **kw: path.write_text("start"))
    elif fault == "summary":
        result.summary["ac_kwh"] += 1
    else:
        result.summary["irradiance_qc"]["total"] = 2
    with pytest.raises((ValueError, OSError)):
        result.export(tmp_path)
    assert snapshot(tmp_path) == original


@pytest.mark.parametrize("name", NAMES)
def test_scenario_collision(tmp_path, monkeypatch, name):
    path = inputs(tmp_path, scenario=name)
    monkeypatch.chdir(tmp_path)
    result = simulate(load_scenario(path.name))
    original = snapshot(tmp_path)
    with pytest.raises(ValueError, match="source"):
        result.export(tmp_path / "alias" / "..")
    assert snapshot(tmp_path) == original


def test_weather_collision(tmp_path, monkeypatch):
    path = inputs(tmp_path, weather="intervals.csv")
    result = simulate(path)
    monkeypatch.chdir(tmp_path)
    original = snapshot(tmp_path)
    with pytest.raises(ValueError, match="source"):
        result.export(".")
    assert snapshot(tmp_path) == original


def test_nonconflicting_source_directory(tmp_path):
    path = inputs(tmp_path)
    original = snapshot(tmp_path)
    simulate(path).export(tmp_path)
    exports.verify_export(tmp_path)
    for name, data in original.items():
        assert (tmp_path / name).read_bytes() == data


def test_invalid_destination(tmp_path):
    target = tmp_path / "file"
    target.write_bytes(b"keep")
    with pytest.raises(OSError):
        simulate(DEMO).export(target)
    assert target.read_bytes() == b"keep"


@pytest.mark.parametrize("kind", ["symlink", "hardlink"])
@pytest.mark.parametrize("name", ["project.yaml", "weather.csv"])
def test_alias_collision(tmp_path, kind, name):
    project = inputs(tmp_path, scenario="project.yaml")
    folder = tmp_path / "out"
    folder.mkdir()
    alias = folder / "provenance.json"
    try:
        if kind == "symlink":
            alias.symlink_to(tmp_path / name)
        else:
            alias.hardlink_to(tmp_path / name)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"{kind} unavailable: {exc}")
    original = snapshot(folder)
    with pytest.raises(ValueError, match="source|symbolic link"):
        simulate(project).export(folder)
    assert snapshot(folder) == original
    assert alias.samefile(tmp_path / name)


def test_unrelated_reserved_name(tmp_path):
    (tmp_path / "summary.json").write_bytes(b"unrelated")
    with pytest.raises(ValueError, match="Incomplete"):
        simulate(DEMO).export(tmp_path)
    assert snapshot(tmp_path) == {"summary.json": b"unrelated"}


def test_api_cli(tmp_path, capsys):
    api, cli = tmp_path / "api", tmp_path / "cli"
    result = simulate(DEMO)
    result.export(api)
    assert main(["run", str(DEMO), "--out", str(cli)]) == 0
    assert json.loads(capsys.readouterr().out) == result.summary
    assert snapshot(api) == snapshot(cli)
    assert exports.verify_export(api) == exports.verify_export(cli)


@pytest.mark.parametrize("collision", [False, True])
def test_cli_failure(tmp_path, capsys, collision):
    path = inputs(tmp_path, scenario="summary.json")
    target = tmp_path if collision else path
    original = snapshot(tmp_path)
    assert main(["run", str(path), "--out", str(target)]) == 2
    out, err = capsys.readouterr()
    assert not out and "Traceback" not in err
    error = json.loads(err)
    assert error["error"] == "invalid_input" and error["message"]
    assert snapshot(tmp_path) == original


@pytest.mark.parametrize("failure", [ValueError("Invalid result"), PermissionError("Folder locked")])
def test_desktop_failure(tmp_path, monkeypatch, failure):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from bdsolar.ui import create_window

    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = create_window()
    result = simulate(DEMO)
    window.display(result)
    messages = []

    def fail(folder):
        raise failure

    monkeypatch.setattr(result, "export", fail)
    monkeypatch.setattr(widgets.QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    monkeypatch.setattr(widgets.QMessageBox, "warning", lambda _, title, msg: messages.append((title, msg)))
    window.save()
    app.processEvents()
    assert messages == [("Export failed", str(failure))]
    assert window.save_button.isEnabled()
    window.close()
