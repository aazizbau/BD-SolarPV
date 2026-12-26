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
    assert cff["version"] == PROJECT["version"]


@pytest.mark.parametrize("project,commit,digest", [
    ("pysam", "4012cab007954dde906b7e8796ab0b329ddecec4",
     "d4b76bf2651a78c5073b1b20d87d79061412fdaeba9631cf40cebd3e2da95101"),
    ("SAM", "e6935c1cedd73196f7225bfc8b45870415ff6784",
     "22b6f0585f60c136d6d3d196acf1cea2e69b9d84ac860125f9401960a7ef5a14"),
])
def test_pinned_upstream_notice(project, commit, digest):
    review = read("docs/licensing/pysam_fixture_provenance.md")
    notices = read("THIRD_PARTY_NOTICES.md")
    link = f"https://github.com/NatLabRockies/{project}/blob/{commit}/LICENSE"
    assert link in review and link in notices
    assert digest in review
    blocks = notices.split("```text\n")[1:]
    assert sum(sha256(b.split("```", 1)[0].encode()).hexdigest() == digest for b in blocks) == 1


def test_reviewed_finance_inputs():
    from test_finance_regression import residential

    review = read("docs/licensing/pysam_fixture_provenance.md")
    for record in (
        "342cf0f1684590a551e8f6197b558bba5a714d8a54acd65e2e6e8c64147f99ec",
        "efe542446eeef3b53e6b72c566e8be85ac33cb7f04e3c283582c753ef971ea2d",
        "f95717ba4ac603e2f92965ac9e0762182f8b2b8550f490fb3168ae3b92525971",
        "SAM runtime JSON | 136 | 1 | 10", "Raw PySAM 8.0.0 preset | 143 | 3 | 1",
        "Configured PySAM 8.0.0 preset | 147 | 0 | 0",
    ):
        assert record in review
    fixture = residential([100] * 25)
    assert sum(map(len, fixture.values())) == 147
    # A change to the reviewed inputs requires a fresh upstream comparison.
    payload = json.dumps(fixture, sort_keys=True, separators=(",", ":")).encode()
    assert sha256(payload).hexdigest() == (
        "7b4ff44244582dc5225717edd53be43670a8b09ce82a53841cd11f1e3397ad24"
    )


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
