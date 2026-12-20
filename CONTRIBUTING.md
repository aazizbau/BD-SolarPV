# Contributing

Use Python 3.12 and install the checkout with `python -m pip install -e ".[dev]"`.
Run `python -m pytest -q` and `python -m build`. For optional tests install
`.[ui,finance,geo]`. Use synthetic inputs for regression tests and document units,
timestamp conventions and numerical tolerances. Keep calculations independent
of network providers and UI imports.

Before any public release, confirm authorship and code licensing, check the
PyPI name, verify the wheel and sdist on both CI platforms and review dataset
rights. BSD-3-Clause is proposed in the roadmap. No license has been granted
by this scaffold. A TestPyPI rehearsal requires a configured trusted publisher
and an approved GitHub environment. Never commit API credentials or site exports.
