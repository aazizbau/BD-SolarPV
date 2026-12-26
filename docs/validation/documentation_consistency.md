# Documentation and distribution checks

At commit `71511d0f7ff58d148e98f74cc052ff7661852265` the checkout
resolved all local Markdown links. The extracted source distribution
had 17 broken links to 13 files. Ten course links expected local notebooks,
four links needed the versioning policy, two needed the physical benchmarks
and one needed the historical audit. The wheel dataset notice expected
a local manifest and roadmap. Each standalone metadata description also
had 22 relative links to 20 distinct targets with no portable base.
These are separate views of the same README and should not be summed.

After Step 1.7D the offline scan found zero unresolved links in the
checkout, all 21 source archive Markdown files, all three wheel notices
and both metadata descriptions. The ten notebooks and synthetic inventory
were checked against the Git tree at the commit above. On Windows with
CPython 3.12 the three README Python blocks and eight example commands
ran from the unpacked archive with optional GIS dependencies available.
The checks used local files and did not request live weather or tariffs.

## Where to work

| Resource | GitHub checkout | Extracted source archive | Installed wheel |
| --- | --- | --- | --- |
| bdsolar and bdsolarpv | src tree | src tree | Both importable |
| CLI and optional desktop client | Install first | Install first | CLI installed, desktop needs ui |
| Synthetic weather, scenario, roofs, districts and client script | examples | examples | Obtain separately |
| Course notebooks and original Streamlit app | notebooks and app/Home.py | Course index links to GitHub | Obtain checkout |
| Scientific guides and historical code audit | docs | Selected guides and original audit | README links to GitHub |
| Automated tests and CITATION.cff | Included | Included | Obtain separately |
| Developer verification scripts and CI configuration | Included | Checkout required | Checkout required |
| Component licences and notices | Root and LICENSES | Root and LICENSES | Distribution metadata under licenses |

Installing a source archive builds an installed package, leaving the
source-only files outside the installation. Extract it separately to use
the examples. The [course index](../course.md) pins notebooks to the
reviewed Git revision. General README links follow main and can evolve.
Keep the archive or matching checkout for a reproducible research record.

## Reproduce

From a checkout with the dev extra and an empty dist folder run

```sh
python -m pytest -q -rs
python -m build
python scripts/verify_docs.py
python scripts/verify_install.py --profile core
```

The offline verifier uses Git to enumerate checkout Markdown and extracts
both fresh local packages into temporary directories. Expect zero broken
links in each file view and each standalone metadata README. It checks
local file targets, known GitHub project paths against checkout files,
example filenames in commands, version and citation agreement and licence
references. It ignores fenced and inline code for link parsing, document
fragments and external sites. It covers the project's Markdown conventions,
not arbitrary HTML, heading correctness or availability of remote URLs.

The installation verifier runs the documentation check before creating
independent environments outside the checkout. Dependency installation
may need network access. It checks both imports, CLI version, Dhaka API
and CLI agreement, verified replay and safe export integrity using copied
fixtures. Expected AC energy is 6.349994912917744 kWh over two synthetic
hours. See the [README](../../README.md) for path privacy, platform setup
and installation from either local artifact. Use the cache transfer
[procedure](cache_integrity.md) to move a simulation without its original
weather path. No field data or public package publication is required.
