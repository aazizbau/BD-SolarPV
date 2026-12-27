# Safe simulation result exports

Use a trusted local directory with a single writer. The public method
`result.export("outputs/dhaka")` still returns None on success. The CLI
`bdsolar run examples/dhaka.json --offline --out outputs/dhaka` and the
desktop Export results button use the same method.

## Directory and verification

| File | Contents |
| --- | --- |
| summary.json | Strict JSON totals, QC counts and warnings |
| intervals.csv | Original columns, including timestamps, power, energy and QC |
| provenance.json | Input snapshot, weather SHA-256, software versions, assumptions and warnings |
| export-manifest.json | Last-published completion marker, version 1, export_id and sha256 map |

Existing readers can still open the three data files. Check the marker
before relying on a set, particularly after a failed or interrupted write.

```python
from bdsolar.exports import verify_export

manifest = verify_export("outputs/dhaka")
print(manifest["export_id"])
```

The verifier checks regular files, parses strict JSON, recomputes the three
SHA-256 digests and checks the entire marker. The shared export ID is
SHA-256 of the UTF-8 bytes of Python's `json.dumps(hashes, sort_keys=True)`.
Identical payload bytes produce the same ID. Line endings or other byte
changes may change it. Hashes detect accidental changes, not malicious
rewrites of both files and marker. This local check does not fetch weather,
repeat the science or authenticate authorship.

Cross-file checks include CSV widths, UTC bounds, interval continuity,
duration, QC counts and summed hours, AC energy and applicable load flows.
Legitimate missing closure ratios are allowed. Warning lists may differ
between summary and provenance.

## Scientific consistency

The same validator checks staged data before publication, the published
payload during verification and compatible unmarked legacy trios before
replacement. Failure raises ValueError without repairing the data. For a
bad interval, inspect the one-based row number, UTC start and quantity
or equation in the diagnostic. Regenerate from reviewed inputs in a
separate folder if the old files are inconsistent.

Interval duration must be positive and match the UTC timestamps. Power,
plane-of-array irradiance and applicable energy quantities must be finite
and nonnegative. AC energy in kWh must equal AC watts times the actual
duration in hours divided by 1000. Period yield in kWh/kWp must equal
total AC kWh divided by the positive installed DC capacity in kWp.
Where demand exists, all four load and flow fields must be present in
both CSV and summary. See the [interval equations](energy_balance_billing.md)
for the current no-storage model.

CSV values are read as binary64. For each equation we allow eight units
in the last place (ULPs) of the expected result, a small budget for
rounding across serialization, multiplication, division and addition.
This scales with the quantity instead of assuming a meter resolution.
The tolerance for a small net exchange depends on the difference itself,
so a large load cannot mask an incorrect small exchange. Zero must match
zero exactly. Summed values use math.fsum and the existing 1e-12 relative
or 1e-12 absolute tolerance in hours or kWh, also requiring exact zero
agreement. These are arithmetic tolerances, not measurement uncertainties.

The manifest checks file integrity. Rebuilding hashes cannot bypass the
equation checks. Consistent edits remain possible. The validator does
not rerun solar position, irradiance QC, temperature, DC conversion,
inverter or pricing models. It cannot establish field accuracy, prove
the inputs are authentic or certify a design.

## Writing and rollback

1. Validate JSON serialization, resolve the folder and check reserved
   paths. An empty destination or one containing only unrelated names is
   usable. Existing marked exports must verify. A complete legacy trio
   without a marker can be replaced after consistency checks. That weaker
   check cannot establish the generation of unmarked files. The public
   verifier always requires the marker.
2. Create a private, uniquely named `.bdsolar-export-*` directory inside
   the destination. Serialize and reread the staged payload and marker.
   Staging leaves previously published files in place.
3. Copy the existing reserved files into the private `previous` subfolder
   and compare hashes. Replace intervals, summary, provenance and finally
   the marker with individual same-filesystem `os.replace` calls. Verify
   the published set again.
4. A handled replacement or final verification failure triggers reverse
   rollback. Restore replaced files from copies and check their hashes,
   or remove newly published files for a first export. Clean up staging
   after success or handled recovery. Unrelated directory contents stay
   untouched. Recovery preserves bytes, without promising file ownership,
   access-control metadata or original hard-link relationships.

## Input protection and privacy

File-backed simulations retain the resolved JSON or YAML scenario location
and weather CSV location privately. Relative paths and directory aliases
are resolved, symbolic links at output file names are rejected and existing
hard links are checked by file identity. The protection also applies to
the manifest. An in-memory Scenario has no original scenario filename
unless loaded through load_scenario. Manually constructed results and
copies reconstructed from public fields cannot recover private path history.

No export-control paths are added to scientific provenance or the manifest.
The original user inputs can themselves contain private paths, coordinates,
consumption and prices. Protect the destination, staging and backups as
carefully as the inputs. Error messages may include local paths. Keep all
of these out of public repositories.

## Responding to errors

* API validation and verification errors raise ValueError. File and recovery
  failures raise OSError or a subclass. CLI export errors use exit 2 with
  invalid_input JSON on stderr and empty stdout. The desktop shows an
  Export failed warning and permits another attempt.
* For a source collision, invalid destination, permission or disk-space
  failure, choose another writable directory or correct permissions and
  free space. Close programs holding output files open. After rollback,
  verify the previous set before using it.
* For missing files, mismatched hashes or inconsistent contents, stop
  reading that directory. Preserve the evidence and rerun the original
  scenario into a fresh folder. Never combine files from separate attempts.
* If rollback fails, ExportRecoveryError names the retained staging folder.
  Stop writers. Copy the entire `previous` set to a separate folder and
  verify there before restoring it. For legacy files or a first export
  without a verified backup, regenerate from the original inputs. If cleanup
  fails, verify the published output before deciding whether to rerun.

## Limits

This is **not an atomic multi-file transaction**. Readers can see a
transitional set. Coordinate access externally and verify while no writer
is active. There is no locking, race protection against changing links,
automatic crash replay, fsync durability guarantee or protection against
power loss, filesystem faults or hostile changes. A crash can leave an old
or missing marker, a mixed set or temporary files. Preserve any abandoned
backup until a complete generation is recovered. A missing marker alone
cannot distinguish a legacy export from an interrupted one. Network shares
may have weaker replacement semantics. Cache writes are outside this change.

Run `python -m pytest -q -rs tests/test_safe_exports.py` for synthetic
failure injection, source protection, recovery and client checks.
