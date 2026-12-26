# Scenario input integrity

## Why a repeated key stops a run

Every mapping must contain unique string keys. Before Step 1.7E.1 the
last declaration won. In temporary copies of the synthetic Dhaka example,
declaring 5 and then 10 kWp gave 12.699989825835488 kWh. Reversing the
order gave 6.349994912917744 kWh. Both could become apparently valid
cached projects. A digest of a normalized project cannot recover an
earlier discarded declaration.

## File rules

JSON parsing checks decoded key names in every object, including those
inside arrays. Escaped spellings that decode to the same name collide.
Comparison is case sensitive within each mapping. Schema validation
still determines the permitted fields. Equal values do not excuse a
duplicate. Verified snapshot JSON uses the same rule after checking
the file digest.

YAML and YML accept one document with ordinary block or flow mappings,
sequences and JSON-compatible scalars. Quote text that PyYAML would
otherwise resolve as a Boolean, number or date. Keys must resolve to
strings. Quoting a key does not create a second namespace. The local
SafeLoader rejects merge keys (including quoted `<<`), collection
aliases, recursion, non-JSON tags and Python object constructors.
Anchors and aliases for scalar values are supported. Expand inherited
sections explicitly and resolve conflicting declarations by hand.
These rules apply to the course YAML migration helper as well.
Global PyYAML behavior is unchanged.

Valid YAML fragment with one declaration per field

```yaml
system:
  capacity_kwp: 5
  dc_ac_ratio: 1.2
```

Invalid JSON fragment

```json
{"system": {"capacity_kwp": 5, "capacity_kwp": 10}}
```

Invalid YAML fragment

```yaml
system:
  capacity_kwp: 5
  "capacity_kwp": 5
```

These fragments illustrate parsing only. For a complete project use
[the Dhaka example](../../examples/dhaka.json).

## Diagnostics and recovery

File-based loading, simulation, sweep, site assessment with scenario
data and caching reject ambiguous declarations before PV calculations
or publication. A Python call such as `load_scenario("project.json")`
raises `ValueError` with a message such as
`Duplicate scenario key 'capacity_kwp'`. YAML duplicates include a
one-based line and column. Diagnostics identify the key without printing
its competing values. The desktop shows the error with export disabled.

For the invalid JSON above, `bdsolar run project.json --offline` exits
with code 2 and empty stdout. Its stderr is

```json
{"error": "invalid_input", "message": "Duplicate scenario key 'capacity_kwp'"}
```

Review the original file with its author, keep one intended declaration
and regenerate any previously normalized snapshot from the corrected
source. Neither an existing cached pair nor an in-memory Scenario can
reveal keys already discarded by another parser. Pass the original file
directly to the loader to detect ambiguity. Ordinary edits to a loaded
editable project remain supported. See [verified replay](cache_integrity.md).

Run `python -m pytest -q tests/test_scenario_duplicate_keys.py` for
the offline regression suite.