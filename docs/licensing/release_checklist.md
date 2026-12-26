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
- [ ] Verify third-party excerpts, scientific references, PySAM fixture
  provenance, templates, fonts and illustrations. Prepare required notices.
- [x] Register original synthetic weather, roof and district fixtures.
- [ ] Verify attribution, provider, privacy
  and redistribution checks for raw data and derivatives.
- [x] Include the approved texts and scope via PEP 639 License-File metadata.
  Omit a blanket expression for different archive contents.
- [ ] Review GitHub licence detection after the changes reach GitHub.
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
- [ ] Close PKG-001 only after approved terms are implemented and verified
  in both archives. Repeat review for each new installer, bundle or image.
