# Redistribution readiness

All approvals remain pending. Record the approver, scope, revision and
evidence for each decision. See the [audit](../audits/02_licensing_and_redistribution.md)
and [dependency inventory](dependency_inventory.csv).

## Maintainer decisions

- [ ] Who holds rights in each component, and who may authorize a licence?
- [ ] Are rights individual, joint or institutional? Do employment, funding,
  commissioned work or assignment terms affect any contribution?
- [ ] Who owns the original course, notebooks and examples? May they ship
  with the library, including both course and application modules?
- [ ] Have external contributors and authors of adapted material granted
  sufficient rights? Which notices must be retained?
- [ ] Should documentation and teaching materials have separate terms?
- [ ] Which terms cover synthetic data, coordinates and derived fixtures?
- [ ] Which code licence best fits reuse, patents and intended GUI integration?

## Pre-release gates

- [ ] Obtain written ownership, contributor and code licence approvals.
- [ ] Verify third-party excerpts, scientific references, PySAM fixture
  provenance, templates, fonts and illustrations. Prepare required notices.
- [ ] Approve separate documentation and dataset terms where applicable.
  Complete the example manifest and verify attribution, provider, privacy
  and redistribution checks for raw data and derivatives.
- [ ] Once authorized, add approved root-level text and matching SPDX
  metadata. Define any exclusions explicitly. Review GitHub licence detection.
- [ ] Refresh the dependency inventory at release versions. Inspect the
  actual transitive and native payload per platform and distribution route.
  Deliver applicable notices, source, replacement or relinking instructions.
- [ ] Build clean packages. Inspect wheel licence files and METADATA against
  approved text and SPDX expression. Check README references and exclusions.
- [ ] Independently inspect sdist licence files, PKG-INFO, tests, examples,
  generated metadata and the wheel rebuilt from that source.
- [ ] Check for credentials, private paths, measurements, site details and
  data without permission. Archive evidence and artifact hashes.
- [ ] Verify CI and clean installations, package name, project links,
  citation, version and release notes. Follow the [release policy](../development/versioning.md).
  Obtain separate authorization before any TestPyPI or PyPI publication.
- [ ] Close PKG-001 only after approved terms are implemented and verified
  in both archives. Repeat review for each new installer, bundle or image.
