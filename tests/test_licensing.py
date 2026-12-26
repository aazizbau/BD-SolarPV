"""Offline checks for the approved terms in checkout and sdist."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import tomllib

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf8"))["project"]
HOLDER = "MD ABDUL AZIZ BHUIYAN"
# OSI BSD-3-Clause with the approved notice and verbatim CC legalcode.txt downloads.
DIGESTS = {
    "LICENSE": "6232564896461aa010cf331d7e005849b8b60c81c7f294e60b0886c49ba153cc",
    "LICENSES/CC-BY-4.0.txt": "9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411",
    "LICENSES/CC0-1.0.txt": "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499",
}


def read(path):
    return (ROOT / path).read_text("utf8")


@pytest.mark.parametrize("path", DIGESTS)
def test_full_legal_text(path):
    assert sha256((ROOT / path).read_bytes()).hexdigest() == DIGESTS[path]


def test_standard_bsd():
    text = " ".join(read("LICENSE").split())
    assert text.startswith("Copyright (c) 2026 " + HOLDER)
    for clause in ("1. Redistributions of source code", "2. Redistributions in binary form",
                   "3. Neither the name", 'CONTRIBUTORS "AS IS"', "POSSIBILITY OF SUCH DAMAGE."):
        assert clause in text


def test_scope():
    text = " ".join(read("LICENSING.md").split())
    for item in (HOLDER, "BSD-3-Clause", "CC-BY-4.0", "CC0-1.0", "notebook code cells",
                 "notebook narrative", "research datasets require separate review",
                 "third-party software", "ChatGPT", "OpenAI Codex"):
        assert item in text
    assert "Separate review and explicit approval required" in read("DATASETS.md")


def test_notices():
    notices = read("THIRD_PARTY_NOTICES.md")
    with (ROOT / "docs/licensing/dependency_inventory.csv").open(encoding="utf8") as f:
        for row in csv.DictReader(f):
            assert row["official_source"] in notices
            assert row["license_expression"] in notices
    assert "PVWattsResidential" in notices and "Alliance for Energy Innovation" in notices


def test_citation():
    cff = yaml.safe_load(read("CITATION.cff"))
    creator = cff["authors"][0]
    assert creator["given-names"] + " " + creator["family-names"] == HOLDER
    assert cff["cff-version"] == "1.2.0" and cff["license"] == "BSD-3-Clause"
    assert cff["repository-code"] == PROJECT["urls"]["Repository"]
    assert cff["version"] == PROJECT["version"] == "0.3.0.dev0"


def test_dataset_register():
    rows = json.loads(read("examples/manifest.json"))["datasets"]
    expected = {"demo.csv": "demo-v1", "roofs.geojson": "pilot-roofs",
                "districts.csv": "districts-v1"}
    assert len(rows) == len(expected)
    assert {r["path"]: r["id"] for r in rows} == expected
    for row in rows:
        assert row["kind"] == "synthetic" and row["license"] == "CC0-1.0"
        assert row["units"] and row["provenance"]
        assert (ROOT / "examples" / row["path"]).is_file()
        assert row["id"] in read("DATASETS.md")
    assert "Excludes" in next(r for r in rows if r["id"] == "pilot-roofs")["scope"]


def test_package_notices():
    assert "license" not in PROJECT
    assert sorted(PROJECT["license-files"]) == sorted([
        *DIGESTS, "LICENSING.md", "THIRD_PARTY_NOTICES.md", "DATASETS.md",
    ])
