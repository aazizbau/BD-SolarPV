# Redistribution readiness

## Current disposition • Step 1.9.2

The maintainer [approved R08 for RC1](../development/maintainer_decisions.md)
on 30 December 2026 for routes A–D and the three identified artifacts.
For 0.3.0, reconcile actual dependencies, inspect the new distributions
and verify notices, attribution, provenance and permission boundaries.
Renew the applicable privacy and redistribution reviews before a final
decision. Bundles, installers and redistribution of native dependencies
remain outside scope.

## Historical disposition • Step 1.7E.5

The [27 December R08 sign-off and build hashes](../development/maintainer_decisions.md)
close R08 only for the reviewed development baseline through
`573eefb98d100a51bc5a5c010970dc24dde0c967`. Repeat privacy and redistribution
verification on the exact final candidate. R12 remains open.
The maintainer confirmed authority and disclosed materials for routes A–D.
Repeat inventory, notice and artifact checks. Review executables, installers,
bundles, containers and native redistribution separately.

## Historical disposition • Step 1.7E.4c

This table records the pre-approval review. The earlier checklist below
preserves dated decisions and prior evidence. See the
[technical report](../audits/06_v0.3.0_redistribution_review.md) for
source boundaries, overlay hashes, dependency inspection and routes.
**R08 remains open.** No legal opinion or release authorization is given.

| Check | Status | Evidence or outstanding requirement |
| --- | --- | --- |
| Independent project and authority | Verified for approved original scope | Personal project declaration and 26 December approval in LICENSING.md. |
| Original software and teaching code | Verified | BSD-3-Clause holder and text checked. Keep copyright, conditions and disclaimer. |
| Documentation and notebook narrative | Verified for originals | CC-BY-4.0 text and attribution scope checked. Identify adaptations. |
| Original synthetic data | Verified for three entries | CC0-1.0 register and manifest agree. Privacy confirmation covers illustrative references without extending the grant to external geography. |
| External contributions | Requires maintainer decision | Confirm authority behind the single Git identity and any off-repository contributions. Obtain missing permissions. |
| Excerpts, templates and reference material | Unable to verify unmarked adaptations | No additional embedded font or illustration found. Confirm origin of examples, derivations and templates, retaining credits or excluding uncleared items. |
| SAM and PySAM residential fixture | Verified for pinned scope | Both upstream notices retained. Original regression fingerprints unchanged. Recheck changes to parameters or solver distribution. |
| External data and derivatives | Not applicable to current registered examples | No new research dataset identified. Require separate provider approval for each layer and permitted derivative before adding it. |
| Dependency inventory | Applicable with conditions | 33 declarations reconciled. Refresh versions and resolved graph per candidate platform. Separate pip installation is the assessed route. |
| Native, transitive and frontend payloads | Requires specialist review before bundling | Current packages contain no dependency binaries. Review Qt options, component notices, assets, sources and replacement rights before any bundling. |
| Executables, installers and containers | Not applicable to current distribution | No such deliverable inspected or approved. Start a separate payload review for each proposed route. |
| Component notices, direct wheel and metadata | Verified for development builds | All six source texts match byte for byte and metadata lists six License-File entries. Mixed terms preclude treating all files as BSD. |
| Source archive and rebuilt wheel | Verified for development builds | Member checks and PKG-INFO comparison passed. Repeat for changed inputs. |
| Root GitHub detection and PKG-001 | Verified historically | Earlier detection and package closure apply to their recorded scope only. |
| Privacy, private paths and credentials | Pending final candidate verification | R07 closed for the [signed development boundary](../development/maintainer_decisions.md) only. Recheck actual candidate and retain reviewed hashes. |
| Version, citation, links, installations and release notes | Pending final candidate verification | Recheck exact final revision, platforms, test skips, migration notes and clean installations. Current checks are development evidence. |
| Approval | Requires maintainer decision | Record R08 disposition and any exceptions. R12 remains separate. No tag, release or publication permission. |

## Historical checklist through Step 1.6C

Step 1.6B records the maintainer's decisions on 26 December 2026.
Repeat artifact checks for every release. See the [historical audit](../audits/02_licensing_and_redistribution.md)
and [dependency inventory](dependency_inventory.csv).

## Maintainer decisions

- [x] MD ABDUL AZIZ BHUIYAN confirmed independent personal project status
  and approved the [component terms](../../LICENSING.md) within his authority.
- [x] Original software, including educational code and notebook code cells,
  uses BSD-3-Clause. Original prose and notebook narrative use CC-BY-4.0.
- [x] Only registered original synthetic data use CC0-1.0. Research data
  require separate decisions. External material retains upstream terms.
- [ ] Have external contributors and authors of adapted material granted
  sufficient rights? Which notices must be retained?

## Pre-release gates

- [x] Record the approved notice and licences for original work.
- [x] Verify the [residential fixture](pysam_fixture_provenance.md) against
  pinned SAM and PySAM releases and retain both complete notices.
- [ ] Review other third-party excerpts, scientific references, templates,
  fonts and illustrations for the proposed release.
- [x] Register original synthetic weather, roof and district fixtures.
- [ ] Verify attribution, provider, privacy
  and redistribution checks for raw data and derivatives.
- [x] Include the approved texts and scope via PEP 639 License-File metadata.
  Omit a blanket expression for different archive contents.
- [x] GitHub detected BSD-3-Clause on the root LICENSE at 0544df9.
- [ ] Refresh the dependency inventory at release versions. Inspect the
  actual transitive and native payload per platform and distribution route.
  Deliver applicable notices, source, replacement or relinking instructions.
- [x] Verify the direct wheel's six notices and METADATA locally.
- [x] Independently inspect sdist licence files, PKG-INFO, tests, examples,
  generated metadata and the wheel rebuilt from that source.
- [ ] Check for credentials, private paths, measurements, site details and
  data without permission. Archive evidence and artifact hashes.
- [ ] Verify CI and clean installations, package name, project links,
  citation, version and release notes. Follow the [release policy](../development/versioning.md).
  Obtain separate authorization before any TestPyPI or PyPI publication.
- [x] Close PKG-001 for the verified wheel and sdist scope in Step 1.6C.
- [ ] Repeat review for any new installer, bundle, image or changed fixture.
