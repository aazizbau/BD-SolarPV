"""Portable, content-addressed local snapshots."""

from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from .schemas import Scenario, _decode_project, load_scenario
from .sources import _parse_weather


def _digest(blob):
    return hashlib.sha256(blob).hexdigest()


def _encode(data):
    return json.dumps(data, sort_keys=True, indent=2, allow_nan=False).encode()


def _regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular snapshot file without symbolic links: {path.name}")
    return path.read_bytes()


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate snapshot key: {key}")
        obj[key] = value
    return obj


def _read_snapshot(path):
    if not re.fullmatch(r"[0-9a-f]{64}\.json", path.name):
        raise ValueError("Expected a lowercase SHA-256 snapshot filename ending in .json")
    path = path.parent.resolve() / path.name
    blob = _regular(path)
    if _digest(blob) != path.stem:
        raise ValueError("Snapshot JSON SHA-256 mismatch")
    try:
        data = json.loads(blob.decode("utf8"), object_pairs_hook=_unique)
        project = load_scenario(Scenario(data, path.parent))
    except RecursionError as exc:
        raise ValueError("Snapshot JSON nesting too deep") from exc
    spec = data["weather"]
    digest = spec.get("sha256", "")
    if not re.fullmatch("[0-9a-f]{64}", digest) or spec["file"] != digest + ".csv":
        raise ValueError("Expected adjacent weather CSV named by its SHA-256")
    frame, actual = _parse_weather(_regular(path.parent / spec["file"]), spec)
    object.__setattr__(project, "_source", path)
    object.__setattr__(project, "_snapshot_id", path.stem)
    return project, frame, actual


def load_snapshot(source: str | Path) -> Scenario:
    """Verify both files now. Simulation rechecks the pair and rejects input edits."""
    return _read_snapshot(Path(source))[0]


def _replay(project):
    current, frame, digest = _read_snapshot(project._source)
    if (project._snapshot_id != current._snapshot_id or
            _encode(project.inputs) != _encode(current.inputs)):
        raise ValueError("Verified snapshot changed in memory. Create an editable project instead.")
    return current, frame, digest


def _check_entry(path, expected):
    if path.is_symlink() or not path.is_file() or path.read_bytes() != expected:
        raise ValueError(f"Cache content mismatch at {path.name}. Preserve the conflicting "
                         "entry and retry in a fresh directory.")


def cache_scenario(source: str | Path | Scenario, directory: str | Path) -> Path:
    """Stage complete files and publish by exclusive hard link, weather first."""
    original = None
    if isinstance(source, Scenario):
        project = load_scenario(deepcopy(source))
        if project._snapshot_id:
            project, _, _ = _replay(project)
    else:
        source = Path(source)
        original = source.read_bytes()
        project = load_scenario(Scenario(_decode_project(source, original), source.resolve().parent))
    spec = project.inputs["weather"]
    weather = project.directory / spec["file"]
    content = weather.read_bytes()
    _, digest = _parse_weather(content, spec)
    data = dict(project.inputs, weather=dict(spec, sha256=digest, file=digest + ".csv"))
    payload = _encode(data)
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    scenario = folder / (_digest(payload) + ".json")
    entries = [(folder / data["weather"]["file"], content), (scenario, payload)]

    def check_sources():
        if isinstance(source, Scenario) and _encode(source.inputs) != _encode(project.inputs):
            raise ValueError("Scenario changed while creating the snapshot")
        if original is not None and source.read_bytes() != original:
            raise ValueError("Scenario changed while creating the snapshot")
        if weather.read_bytes() != content:
            raise ValueError("Weather changed while creating the snapshot")

    with tempfile.TemporaryDirectory(dir=folder, prefix=".bdsolar-cache-") as tmp:
        stage = Path(tmp)
        for path, blob in entries:
            if path.exists() or path.is_symlink():
                _check_entry(path, blob)
            with (stage / path.name).open("xb") as out:
                out.write(blob)
            _check_entry(stage / path.name, blob)
        load_snapshot(stage / scenario.name)
        for path, blob in entries:
            check_sources()
            if not path.exists():
                try:
                    os.link(stage / path.name, path)
                except FileExistsError:
                    pass  # Never replace a name created after the existence check.
            _check_entry(path, blob)
        check_sources()
    return scenario
