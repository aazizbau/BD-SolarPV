"""Offline documentation checks for a checkout and its two fresh distributions."""

import argparse
from email.parser import BytesParser
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import tomllib
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/aazizbau/BD-SolarPV/blob/"
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf8"))["project"]
VERSION = PROJECT["version"]
COURSE_REF = "71511d0f7ff58d148e98f74cc052ff7661852265"


def links(text):
    """Inline and reference-style file links outside Markdown code."""
    fence = ""
    for line in text.splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = ""
            continue
        start = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if start:
            fence = start[1]
            continue
        line = re.sub(r"(`+).*?\1", "", line)
        for match in re.finditer(r"(?:\]\(|^ {0,3}\[[^]]+\]:)\s*(?:<([^>]+)>|([^\s)]+))", line):
            target = match[1] or match[2]
            url = urlsplit(target)
            if not url.scheme and not url.netloc and url.path:
                yield unquote(url.path)
            elif target.startswith(REPO):
                yield target


def inspect(label, root, documents, metadata=False):
    errors = []
    for path, text in documents.items():
        for link in links(text):
            if link.startswith(REPO):
                ref, _, name = link[len(REPO):].partition("/")
                target = ROOT / unquote(urlsplit(name).path)
                if target.is_file() and target.resolve().is_relative_to(ROOT):
                    if ref in ("main", COURSE_REF):
                        continue
            else:
                target = (root / path).parent.joinpath(link).resolve()
                if not metadata and target.is_relative_to(root) and target.exists():
                    continue
            errors.append((path, target))
    print(f"{label}: {len(errors)} broken links, {len({p for _, p in errors})} distinct targets")
    for source, target in errors:
        print(" ", source, "->", target.relative_to(root) if target.is_relative_to(root) else target)
    return len(errors)


def resources(root, documents, notebooks):
    """Check actual example paths separately, including those in command snippets."""
    errors = []
    required = {"CITATION.cff", *PROJECT["license-files"], "docs/validation/pv_physics.md",
                "docs/development/versioning.md", "docs/validation/documentation_consistency.md"}
    for text in documents.values():
        required.update(re.findall(r"\bexamples/[\w.-]+\.(?:geojson|json|csv|py)\b", text))
    for name in sorted(required):
        if not (root / name).is_file():
            errors.append(f"Missing {name}")
    citation = (root / "CITATION.cff").read_text("utf8")
    if f'version: "{VERSION}"' not in citation.splitlines():
        errors.append("Citation version mismatch")
    course = (root / "docs/course.md").read_text("utf8")
    expected = {REPO + COURSE_REF + "/" + name for name in notebooks}
    if not expected or not expected.issubset(links(course)) or not (ROOT / "app/Home.py").is_file():
        errors.append("Check checkout-only course resources")
    for error in errors:
        print(root, error)
    return len(errors)


def check(dist):
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md"],
        cwd=ROOT).decode("utf8").rstrip("\0").split("\0")
    notebooks = subprocess.check_output(
        ["git", "ls-files", "--", "notebooks/*.ipynb"], cwd=ROOT, text=True).splitlines()
    docs = {n: (ROOT / n).read_text("utf8") for n in names if (ROOT / n).is_file()}
    errors = inspect("checkout", ROOT, docs) + resources(ROOT, docs, notebooks)
    for pattern in ("*.tar.gz", "*.whl"):
        archive, = dist.glob(pattern)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            if pattern == "*.tar.gz":
                with tarfile.open(archive) as package:
                    package.extractall(root, filter="data")
                root, = root.iterdir()
                info = root / "PKG-INFO"
            else:
                with zipfile.ZipFile(archive) as package:
                    package.extractall(root)
                info, = root.glob("*.dist-info/METADATA")
            docs = {p.relative_to(root): p.read_text("utf8") for p in root.rglob("*.md")}
            print(pattern, len(docs), "Markdown files")
            errors += inspect(pattern, root, docs)
            if pattern == "*.tar.gz":
                errors += resources(root, docs, notebooks)
            else:
                for name in PROJECT["license-files"]:
                    if not (info.parent / "licenses" / name).is_file():
                        print("Missing wheel notice", name)
                        errors += 1
            msg = BytesParser().parsebytes(info.read_bytes())
            body = msg.get_payload(decode=True).decode("utf8").replace("\r\n", "\n")
            if (msg["Version"] != VERSION or f"**Current version:** `{VERSION}`" not in body
                    or body.strip() != (ROOT / "README.md").read_text("utf8").strip()):
                print(pattern, "metadata version or README mismatch")
                errors += 1
            for name in ("LICENSE", "LICENSING.md", "THIRD_PARTY_NOTICES.md", "CITATION.cff"):
                if REPO + "main/" + name not in links(body):
                    print(pattern, "missing README reference", name)
                    errors += 1
            errors += inspect(pattern + " metadata", root, {"README": body}, metadata=True)
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist-dir", type=Path, default=ROOT / "dist")
    raise SystemExit(bool(check(parser.parse_args().dist_dir)))
