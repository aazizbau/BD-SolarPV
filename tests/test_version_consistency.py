"""Check source declarations without importing an installed distribution."""

import ast
from pathlib import Path
import re
import tomllib

from packaging.version import Version
import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
FILES = ("pyproject.toml", "src/bdsolar/__init__.py", "CITATION.cff",
         "CHANGELOG.md", "README.md")


def fallback(source):
    value, = (
        node.value
        for block in ast.parse(source).body if isinstance(block, ast.Try)
        for handler in block.handlers
        if isinstance(handler.type, ast.Name) and handler.type.id == "PackageNotFoundError"
        for node in handler.body if isinstance(node, ast.Assign)
        for target in node.targets if isinstance(target, ast.Name) and target.id == "__version__"
    )
    return ast.literal_eval(value)


def check_versions(files):
    project, init, citation, changelog, readme = FILES
    version = tomllib.loads(files[project])["project"]["version"]
    parsed = Version(version)
    assert str(parsed) == version, project
    assert len(parsed.release) == 3 and not parsed.epoch and parsed.local is None, project

    current, = re.findall(r"^## (\S+) \(unreleased\)$", files[changelog], re.MULTILINE)
    declared, = re.findall(r"^\*\*Current version:\*\* `([^`\s]+)`$", files[readme], re.MULTILINE)
    versions = {
        init: fallback(files[init]),
        citation: yaml.safe_load(files[citation])["version"],
        changelog: current,
        readme: declared,
    }
    for path, actual in versions.items():
        assert actual == version, f"{path} declares {actual!r}, expected {version!r}"


def test_checkout_versions():
    check_versions({path: (ROOT / path).read_text(encoding="utf-8") for path in FILES})


def sample():
    return dict(zip(FILES, [
        '[project]\nversion = "0.4.0.dev1"',
        'try:\n    __version__ = version("bd-solarpv")\n'
        'except PackageNotFoundError:\n    __version__ = "0.4.0.dev1"',
        'cff-version: 1.2.0\nversion: "0.4.0.dev1"',
        '## 0.4.0.dev1 (unreleased)\n\n## 0.3.0\n',
        '**Current version:** `0.4.0.dev1`\nExample schema 0.3.0, target 1.0.0.',
    ], strict=True))


def test_historical_entries_and_examples():
    check_versions(sample())


@pytest.mark.parametrize("path", FILES)
def test_mismatch(path):
    files = sample()
    files[path] = files[path].replace("0.4.0.dev1", "0.3.0")
    with pytest.raises(AssertionError) as error:
        check_versions(files)
    assert (path if path != FILES[0] else FILES[1]) in str(error.value)


@pytest.mark.parametrize("bad", ["v0.4.0", "0.4", "invalid"])
def test_reject_noncanonical_version(bad):
    with pytest.raises((AssertionError, ValueError)):
        check_versions({k: v.replace("0.4.0.dev1", bad) for k, v in sample().items()})
