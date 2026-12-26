# Redistribution readiness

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
