# Maintainer decision record

## 27 December 2026 • Scientific Engineering Baseline

Decision authority and source: MD ABDUL AZIZ BHUIYAN, explicit maintainer
instructions for Step 1.7E.4b, following revision
`c2d023a21770366198082fcb4cec70200d534e53`.

1. The [BD-SolarPV v0.3.0 Scientific Engineering Baseline scope](v0.3.0_scope.md)
   is approved. Reviewed supplied records support district ranking arithmetic.
   Applying rankings to real districts remains experimental.
2. The documented [residual risk deferrals](../audits/04_v0.3.0_residual_risk_register.md)
   are accepted subject to their restrictions, proposed milestones and
   measurable closure criteria. This decision closes no technical finding.
3. MD ABDUL AZIZ BHUIYAN is project owner, lead maintainer, release approval
   authority and coordinating owner for every outstanding risk. Functional
   roles in the register describe review needs without assigning individuals.
4. The maintainer will appoint independent specialist reviewers when required.
5. R07 (privacy), R08 (redistribution) and R12 (candidate evidence and
   authorization) must all be completed before GitHub milestone approval.
   The [privacy assessment](../audits/05_v0.3.0_privacy_review.md) awaits
   explicit reviewer sign-off. Scope approval grants no final approval.
6. Development and version tracking remain exclusively on GitHub under
   the [version policy](versioning.md).
7. Keep `0.3.0.dev0`. No version change, tag, GitHub Release, TestPyPI
   or PyPI publication is authorized.

Record subsequent decisions separately with date, authority, reviewed
revision and supporting evidence. See [privacy handling](privacy_and_data_handling.md)
for preparing material for review.

## 27 December 2026 • R07 privacy sign-off

Reviewer and decision authority: **MD ABDUL AZIZ BHUIYAN**. The maintainer
reviewed the [original assessment and limitations](../audits/05_v0.3.0_privacy_review.md)
and confirmed the synthetic origin of the demonstration weather, electricity
consumption, rooftop polygons and district records and the suitability of
their illustrative geographical references for public sharing.

The accepted boundary covers revision
`c2d023a21770366198082fcb4cec70200d534e53`, these development archives
and the documentation changes at
`484bc0d2dcdf755a1a7c0ba5cf9cbfaae924fd15`.

| Artifact | Reviewed SHA-256 |
| --- | --- |
| Direct wheel | `84bfe3ed6d01d5b29f6cc3717a94b595e96df750472b01eb8aca815471251595` |
| Source archive | `82ed6c031f785606ea8e27a9eee7b6cab6ae1509be17be5cc81806d65733bc5d` |
| Rebuilt wheel | `31871022952759082ab1ce65e7b2e0a3b84ba134f02f31b515f5d8b64054416a` |

The reviewer accepts restricted handling for user-generated exports,
caches, recovery files and diagnostics. Historical revisions and external
copies remain excluded. **R07 is closed only for this development baseline.**
Renew privacy verification on the exact final candidate. R08 and R12
remain outstanding. The maintainer authorized Step 1.7E.4c only, with
no version change, Git tag, GitHub Release, TestPyPI or PyPI publication.

## 27 December 2026 • R08 redistribution sign-off

Reviewer and authority: **MD ABDUL AZIZ BHUIYAN**. The reviewer examined
the assessment, inventory, component terms and limitations. He confirms
that the Git author identity represents him or work he authorized, and
his licensing authority over original contributions within his ownership.
BD-SolarPV remains an independently initiated personal scientific software
project. To his knowledge there are no undisclosed outside contributions,
copied implementations, adapted learning materials, templates, illustrations
or datasets with unresolved redistribution permissions. Disclosures for
ChatGPT, OpenAI Codex, scientific references, SAM, PySAM and other external
materials continue to apply.

**R08 closed for the reviewed development baseline only.** This covers
the [Step 1.7E.4c evidence](../audits/06_v0.3.0_redistribution_review.md)
and revision `573eefb98d100a51bc5a5c010970dc24dde0c967`. The earlier
builds used `484bc0d2dcdf755a1a7c0ba5cf9cbfaae924fd15` with two
uncommitted overlays. The SHA-256 evidence is retained below.

| Reviewed input or output | SHA-256 |
| --- | --- |
| THIRD_PARTY_NOTICES.md | `2c895e54b5385d17a729dce1f09cd4bdfa5a0ca0301e5d8443414f69a96cb8fd` |
| docs/licensing/dependency_inventory.csv | `09222c0481d9cfba610af258efde4114a1c14e5d6a36e79a7479607c966022f2` |
| Direct wheel | `9768c033eb829d3d79afd862fececef0cdaebf89007967b75696dbbd21e953f3` |
| Source archive | `b0bf1ae5e81a0797936dbaf17767a9e7b9ebd91f0e70713aaf033f1588b97078` |
| Rebuilt wheel | `ef2d2d455ee8accfdc35d6b17db04f3c9fd97df4c066c6772fd1d7863cc7d5b8` |

Approved routes are GitHub source, Python source distribution, Python
wheel and separate pip dependency installation. Original software retains
BSD-3-Clause, original documentation and educational prose CC BY 4.0,
and only registered original synthetic datasets CC0 1.0. Scientific research
datasets need separate review. External materials retain upstream terms.
Review standalone executables, installers, bundled environments, containers
and redistribution of third-party native components separately before use
as distribution routes.

Repeat verification of the exact final candidate, dependency inventory,
notices and distribution artifacts. This is restricted approval without
unrestricted legal clearance. R12 remains open. Only Step 1.7E.5 assessment
is authorized. No version change, tag, GitHub Release, TestPyPI or PyPI
publication is authorized.

## 28 December 2026 — Step 1.8.2 candidate preparation

MD ABDUL AZIZ BHUIYAN authorises local preparation of `0.3.0rc1`
on `release/0.3.0rc1` from approved base
`c91d74d5121d41efa03039684a2f7f6b41172019`. This extends the earlier
authority to version alignment, draft notes and preliminary checks
within the [Scientific Engineering Baseline](v0.3.0_scope.md).

The accepted [migration guidance](../validation/cache_integrity.md)
keeps verified replay separate from editable designs. Preserve the
cached pair, use a new project path for site assessment and supply
that path or an editable Scenario for sweeps. The
[residual limitations](../audits/04_v0.3.0_residual_risk_register.md)
continue to apply, including synthetic inputs, uncalibrated screening,
illustrative billing and experimental finance, desktop and GIS features.

Candidate R07 and R08 reviews remain pending. R12 stays open.
MD ABDUL AZIZ BHUIYAN reserves final approval after Step 1.8.3 evidence
on the exact clean committed revision. This authority excludes automatic
commit, push or merge, scientific or dependency changes, final version
transition, 0.4 work, tags, GitHub Releases, publishing workflows and
TestPyPI or PyPI uploads. See the [draft notes](v0.3.0rc1_notes.md).
