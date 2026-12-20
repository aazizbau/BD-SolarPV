"""Create replayable, local snapshots without contacting any provider."""

import hashlib
import json
from pathlib import Path

from .schemas import Scenario, load_scenario
from .sources import read_weather


def cache_scenario(source: str | Path | Scenario, directory: str | Path) -> Path:
    """Save a validated scenario and its weather under content-addressed names."""
    project = load_scenario(source)
    spec = project.inputs["weather"]
    _, digest = read_weather(project.directory, spec)
    content = (project.directory / spec["file"]).read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError("Weather changed while creating the snapshot")
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    csv = folder / f"{digest}.csv"
    weather = dict(spec, sha256=digest, file=csv.name)
    data = dict(project.inputs, weather=weather)
    payload = json.dumps(data, sort_keys=True, indent=2, allow_nan=False).encode()
    scenario = folder / (hashlib.sha256(payload).hexdigest() + ".json")
    for path, blob in [(csv, content), (scenario, payload)]:
        try:
            with path.open("xb") as out:
                out.write(blob)
        except FileExistsError:
            if path.read_bytes() != blob:
                raise ValueError("Cache content mismatch")
    return scenario
