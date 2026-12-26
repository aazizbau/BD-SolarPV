# Versioning and releases

[GitHub](https://github.com/aazizbau/BD-SolarPV) is the authoritative
development repository. Keep development builds, candidates and milestones
from 0.3.0 through 0.9.x on GitHub. Reserve public PyPI publication for
an explicitly approved stable 1.0.0 and subsequent approved stable releases.
No version change, merge, tag or GitHub Release authorises an upload.

## Choosing an identifier

Set `[project].version` in [pyproject.toml](../../pyproject.toml) manually.
Use canonical [PEP 440](https://peps.python.org/pep-0440/) identifiers
with three release numbers and no leading `v`. Increment the major number
for incompatible public API changes after 1.0, minor for compatible features
and patch for corrections. Reset lower components when incrementing.
During 0.x, document breaking changes and migrations at minor milestones.
Explain numerical changes even in a patch.

| Package version | Meaning |
|---|---|
| `0.3.0.dev0` | Initial development series for 0.3 |
| `0.3.0.dev1` | Next deliberately distinguished development build |
| `0.3.0rc1` | First candidate for milestone review |
| `0.3.0` | Final GitHub milestone for this cycle |
| `0.3.1` | Corrective GitHub milestone |
| `0.4.0.dev0` | Start of the next feature cycle |
| `1.0.0rc1` | Candidate for stable review on GitHub |
| `1.0.0` | First intended stable public version, pending approval |

Several development commits can share one version. Identify each by
`git rev-parse HEAD`. Use annotated tags such as `v0.3.0`, `v0.4.0`
and `v1.0.0` on reviewed commits. A candidate tag such as `v0.3.0rc1`
should be marked as a prerelease on GitHub. Never move a published tag.
Issue a new identifier for a correction.

## Keeping versions aligned

Update the source declaration, the `PackageNotFoundError` fallback in
`src/bdsolar/__init__.py`, top-level `version` in `CITATION.cff`,
README **Current version** line and the single `## VERSION (unreleased)`
changelog heading together. Keep that heading through candidate verification
and tagging. Record the actual publication in GitHub release notes. In the
next development commit archive the prior heading with its verified release
date and open the new unreleased entry alongside the next version bump.
Retain historical entries. Update the README status prose when appropriate.

At runtime `bdsolar.__version__` prefers installed `bd-solarpv` metadata.
The fallback applies only when that distribution is absent. An older
installation may differ from a checkout. The source tests inspect the
fallback via AST without importing the package. Reinstall after a bump and
check installed metadata separately in a fresh environment per artifact.

## Scientific records

Record the package version and full commit SHA together. Use a clean checkout
or archive the local diff. Save the scenario, input hashes, time convention,
model settings, warnings, outputs, dependency versions and platform.
Cite each data source separately. Track these identifiers independently
when available and record missing identifiers explicitly.

| Object | Identifier to record |
|---|---|
| Software | Distribution version and full Git SHA |
| Scenario schema | Schema revision used to interpret the input |
| Weather | Provider, dataset edition, observation period and checksum |
| Building footprints | Source release, area or tile and checksum |
| Tariff rules | Utility, rule revision and effective dates |
| Solar potential atlas | Atlas edition and input manifest revision |
| Scientific quality control | Method revision, thresholds and mode |

A software bump does not advance these other identifiers. This policy
introduces no new dataset fields.

## Working on GitHub

Keep `main` usable. Small maintainer edits can follow the existing direct
workflow. For substantial work branch from main, request review on a pull
request and merge after checks pass. Use `feature/*` for capabilities,
`fix/*` for corrections, `test/*` for verification, `docs/*` for writing
and `release/*` for milestone preparation. See the
[contribution guide](../../CONTRIBUTING.md) for commit examples and tests.

[Package tests](https://github.com/aazizbau/BD-SolarPV/blob/main/.github/workflows/tests.yml) run on push and pull
request on Windows and Ubuntu with core and expanded extras across
[CPython 3.12–3.14](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/python_compatibility.md). They run
pytest, build both artifacts and exercise the offline CLI and Python client
outside the checkout in a [fresh environment per artifact](https://github.com/aazizbau/BD-SolarPV/blob/main/docs/validation/package_installation.md).
These jobs do not publish.

The [TestPyPI workflow](https://github.com/aazizbau/BD-SolarPV/blob/main/.github/workflows/testpypi.yml) accepts only
manual dispatch. It builds and tests on Ubuntu, then its dependent job
downloads the artifacts and requests an identity token in the `testpypi`
environment to upload to TestPyPI. Dispatch can lead directly to upload.
Defer it until final stable release preparation, obtain explicit approval
first and verify environment protections and trusted publisher configuration.
No production PyPI workflow exists in this checkout.

## Release checklist

- [ ] Agree on scope, review open audit findings and document accepted risks.
- [ ] Verify a clean tree with `git status --porcelain` and record the full SHA.
- [ ] Align all five version declarations, changelog, authorship and citation details.
- [ ] Pass all applicable CI jobs on Windows and Ubuntu for the exact revision.
- [ ] Pass the [physical benchmarks](../validation/pv_physics.md) and review Dhaka results and tolerances.
- [ ] Build and inspect wheel and sdist contents, versions and checksums.
- [ ] Install each artifact in a separate fresh environment outside the checkout.
- [ ] Compare installed metadata, API and CLI outputs on the same offline fixture.
- [ ] Document limitations, compatibility changes, migration steps and data gaps.
- [ ] Verify approved component terms in each archive and review third-party and dataset attribution.
- [ ] Prepare a matching tag and GitHub Release with reviewed notes and artifact hashes.
- [ ] Confirm maintainer approval before tagging and issuing the GitHub milestone.
- [ ] For final stable preparation only, separately approve any TestPyPI rehearsal.
- [ ] For stable 1.0.0 or later only, confirm namespace ownership and obtain separate explicit PyPI approval for the exact artifacts.
