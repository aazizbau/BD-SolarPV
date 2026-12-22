# Audit follow-up

The [original audit](01_codebase_audit.md) records findings at its reviewed
revision. Follow-up evidence belongs here without changing that report.

## PKG-002 — Open, partially addressed

Step 1.4.1 adds [independent installation checks](../validation/package_installation.md)
for wheel and sdist, each with core and `[all]` requirements. Each check
exercises installed imports, package provenance, dependency consistency
and the offline Dhaka API and CLI outside the checkout.

Local evidence for 0.3.0.dev0 on Windows with CPython 3.12.16 covers
both profiles and both artifacts. All four passed. Both source checks
were repeated with unique archive URLs to confirm independent builds.

Step 1.4.2 configures a [12-job matrix](../validation/python_compatibility.md)
for Windows and Ubuntu on CPython 3.12, 3.13 and 3.14. CI results are pending.
Before closure, review both platforms for the same revision,
verify minimum dependency versions and other supported Python minors,
and cover the supported combinations of individual extras. One successful
resolver selection per profile cannot establish that wider compatibility.
