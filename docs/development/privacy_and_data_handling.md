# Privacy and data handling

Use this checklist before sharing a scenario, support report, notebook or
archive. See the [R07 review](../audits/05_v0.3.0_privacy_review.md) and
[maintainer decisions](maintainer_decisions.md).

## Collect and separate

- Establish permission, purpose, allowed recipients and retention dates
  before collecting meter readings, roof surveys or financial records.
  Keep originals and identity mappings separately in access-controlled,
  encrypted storage outside the checkout and public synchronization folders.
  Limit access to people who need it. Include backups in the retention plan.
- Treat interval loads as occupancy information. Even aggregates can reveal
  individual consumption over a short period. Check whether timestamps,
  tariff class, building shape, station and coordinates together identify a
  person. Removing names alone is insufficient.
- For demonstrations invent values independently, including dates, demand
  patterns, prices and identifiers. Prefer schematic polygons. Review
  coordinate precision and possible overlap with actual homes or restricted
  sites. Document construction, units, rights and missing values. Reconcile
  the manifest and dataset register before submission. Keep source data
  outside the public example tree.

## Preserve private reproducibility

Keep the unedited project, original bytes, assumptions, dependency versions,
trusted digests and verified results together in the restricted archive.
A SHA-256 hash supports integrity checking. It provides no encryption or
confidentiality and may allow records to be linked between releases.

- Inspect the actual weather file, including unused columns. Cached CSV
  retains the entire file. A digest filename still contains the original
  data. Protect cached JSON, exports, staging folders and recovery backups
  under the same access rules.
- Inspect provenance for paths, identifiers, site and rates. A relative
  weather reference can avoid publishing a workstation directory. Review
  the filename itself. Check intervals, summary, warning text, screenshots,
  CLI output, error streams, notebook history and CI logs separately.
- If publication fails, isolate both the destination and recovery directory.
  Follow [export recovery guidance](../validation/safe_exports.md) before
  cleanup. Restrict access to temporary storage. Ordinary deletion cannot
  guarantee erasure from backups or synced devices.

## Prepare a separate sharing copy

1. Work in a new private folder. Copy only approved fields into a new
   scenario and CSV. Replace sensitive paths, times, load profiles, rates,
   IDs and geometry with independent examples or approved aggregates.
   Review small groups and joinability. Obtain permission for derivatives.
2. Label changes and scientific limitations. Rerun the new scenario,
   generate fresh exports and verify them. Preserve the original manifest
   privately. Never edit a verified pair in place or present synthetic
   output as measured evidence.
3. Review notebook source and raw JSON, including hidden cells, execution
   history, widget state, attachments, outputs and kernel paths. Clear
   unnecessary outputs in the sharing copy. Inspect image metadata, visible
   text, maps and GPS tags. Exclude checkpoints and embedded files unless
   individually cleared.
4. Review the staged file list, archive members and generated metadata
   offline. Share only reviewed artifacts through an authorized channel.
   Record reviewer, permitted use, revision, hashes, destination and expiry.
5. Keep secrets in approved private credential storage. If exposure is
   suspected, stop sharing, restrict affected logs and artifacts, notify
   the maintainer through a private channel and revoke or rotate credentials
   promptly. Assess copies and access history. Report only redacted location
   and category. Coordinate any history remediation separately.

## Local exclusions

The existing ignore rules cover local data and outputs with exceptions,
environment files, Streamlit secrets, notebook checkpoints, logs and
common build folders. They cannot protect tracked files, arbitrary export
destinations or force-added files. Prefer private storage outside Git.
If standardizing local scratch space, consider only reserved root folders
`/private-research/` and `/local-snapshots/` after checking for tracked
content. Avoid extension-wide exclusions for CSV, JSON, YAML, notebooks
or GeoJSON. Review with `git status --short` and `git check-ignore -v`
locally without posting private paths.
