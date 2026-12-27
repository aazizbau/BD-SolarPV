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
