# Offline cache integrity

## Create and replay

Run from the checkout with BD-SolarPV installed.

```python
from bdsolar import cache_scenario, load_snapshot, simulate

path = cache_scenario("examples/dhaka.json", "outputs/cache")
snapshot = load_snapshot(path)
result = simulate(snapshot, offline=True)
assert result.provenance["snapshot_sha256"] == path.stem
print(result.summary["ac_kwh"])
```

```sh
bdsolar cache examples/dhaka.json --out outputs/cache
# Substitute the project path printed in the JSON response.
bdsolar run "outputs/cache/<sha256>.json" --snapshot --offline
```

The synthetic Dhaka example gives about 6.349995 kWh over two hours.
Copy the JSON and its referenced CSV together to replay offline with
no source project. Load the new path after moving. Both files must
remain available through simulation. A verified CLI input failure
returns exit code 2 with invalid_input JSON on stderr and empty stdout.

## Identity and editing

Each lowercase 64-digit hexadecimal filename stem is the SHA-256 of
the exact stored bytes. The weather CSV is copied unchanged. The JSON
represents the validated inputs with a portable CSV basename and
weather.sha256, serialized with sorted keys and two-space indentation.
Its hash identifies this representation, which can differ from the source
JSON or YAML. Identical CSV bytes can serve many scenarios.

Verified replay requires UTF-8 JSON with unique keys and a valid schema.
The weather reference must equal the recorded digest plus .csv in the
same directory. Absolute paths, traversal and symbolic links at either
entry are refused. Simulation reopens and verifies the pair, checks
the in-memory inputs against the verified JSON and uses the weather
parsed from the checked bytes. A changed file or edited input fails.
The result records snapshot_sha256 and weather_sha256 without adding
local cache directories. Model settings, QC policy and interval timestamps
travel with the pair. Keep software versions for numerical comparisons.
Checksums establish content integrity. Anyone can create another valid
pair, so retain the expected digest separately from a trusted source
when identity matters. Checksums cannot authenticate authorship.

## Migrating tilt sweeps and reference site assessments

A verified object represents the exact reviewed inputs. A sweep replaces
tilt and a site assessment builds a 1 kWp reference system. Neither
operation can claim the original identity. Both reject a verified object
with ValueError after ordinary scenario validation, even for an unchanged
tilt or an empty sweep. Invalid sizing still reports the original field
or rating error. Use explicit replay to check for damaged cache files.

A plain path or `load_scenario(path)` is editable even for a hash-shaped
filename. A declared weather checksum is still enforced. Passing an
already verified object through `load_scenario` preserves its identity.

For `assess_site()`, supply an ordinary JSON or YAML path (str or Path)
as `data`, or omit it for an assessment without project data. For
`sweep()`, supply the project path or an editable Scenario loaded from it.

If your code called `sweep(snapshot, tilts)` or supplied a snapshot to
`assess_site`, replay it first. Create a new private directory and keep the
cached pair untouched. Starting with the path from the example above:

```python
from pathlib import Path
import json
import shutil

from bdsolar import assess_site, load_scenario, sweep

snapshot = load_snapshot(path)
original = simulate(snapshot, offline=True)
folder = Path("outputs/edited")
folder.mkdir(parents=True, exist_ok=False)
csv = snapshot.inputs["weather"]["file"]
shutil.copyfile(snapshot.directory / csv, folder / csv)
project = folder / "design.json"
project.write_text(json.dumps(snapshot.inputs, indent=2), encoding="utf8")
# Edit design.json as needed before running.
editable = load_scenario(project)
edited = simulate(editable)
assert "snapshot_sha256" not in edited.provenance
rows = sweep(editable, [10, 23, 35])
site = editable.inputs["site"]
assessment = assess_site(site["lat"], site["lon"], data=project)
```

## Publication and recovery

Creation validates the schema and weather, compares source content again
around publication, stages both files in a private temporary directory
inside the destination and verifies their bytes and replay structure.
Exclusive hard links publish complete files without replacing existing
names. Weather comes first. The JSON is the completion indicator.
Identical entries are reused. A conflicting entry stops creation.

After a handled error, staging is cleaned up. Retry the cache command
after fixing permissions, storage space or changing inputs. A completed
CSV left by a failed JSON publication is reusable. If an entry is
corrupt, preserve the directory for investigation and rebuild from
trusted originals into a fresh directory. Never rename damaged bytes
to make the verifier accept them. A CSV may serve other projects.

Use a trusted, private local filesystem supporting hard links and one
writer. Unsupported filesystems can reject publication. Source checks
cannot detect every concurrent edit or link swap. There is no locking,
two-file transaction, power-loss durability guarantee or automatic
eviction. A crash may leave .bdsolar-cache-* staging directories.
Check for active writers before manually inspecting or removing leftovers.
Verify the pair after interruption. Keep cache files and staging private
because coordinates, usage, prices and user metadata can be sensitive.

Run `python -m pytest -q -rs tests/test_cache_integrity.py` for offline
regression tests.
