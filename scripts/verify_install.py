"""Verify a wheel and sdist independently with Python 3.12+ and stdlib only."""

import argparse
import csv
from email.parser import BytesParser
import hashlib
import importlib
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import tarfile
import zipfile
import tomllib
from urllib.parse import urlsplit
from urllib.request import url2pathname


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "ac_kwh": 6.349994912917744, "period_hours": 2, "load_kwh": 3.5,
    "self_use_kwh": 2.9986202618821274, "import_kwh": 0.5013797381178728,
    "export_kwh": 3.3513746510356164, "savings_bdt": 40.04032657192812,
}
OPTIONAL = {
    "ui": ("PySide6.QtWidgets",),
    "finance": ("PySAM.Cashloan",),
    "geo": ("shapely", "geopandas", "rasterio", "pyproj"),
    "weather": ("requests", "xarray", "pyarrow"),
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def compare(label, actual, expected):
    require(math.isfinite(actual) and math.isclose(actual, expected, abs_tol=1e-9, rel_tol=1e-10),
            f"{label}: got {actual}, expected {expected}")


def check_exports(folder, summary):
    saved = json.loads((folder / "summary.json").read_text("utf8"))
    require(saved == summary, f"{folder} summary export differs")
    provenance = json.loads((folder / "provenance.json").read_text("utf8"))
    require(isinstance(provenance, dict) and provenance, f"{folder} missing provenance")
    for key, expected in EXPECTED.items():
        compare(f"{folder} {key}", summary[key], expected)
    require(summary["irradiance_qc"]["passed"] == 3, f"{folder} QC summary")
    require("Synthetic example. Do not use as measured weather." in summary["warnings"],
            f"{folder} missing synthetic warning")
    with (folder / "intervals.csv").open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 3, f"{folder} expected three intervals")
    for i, row in enumerate(rows, 1):
        require(row["irradiance_qc"] == "PASS", f"{folder} QC record {i}")
        for key in ("hours", "poa_w_m2", "dc_w", "ac_w", "ac_kwh", "load_kwh"):
            require(math.isfinite(float(row[key])), f"{folder} nonfinite {key} record {i}")
    for column, key in (("ac_kwh", "ac_kwh"), ("hours", "period_hours"), ("load_kwh", "load_kwh")):
        compare(f"{folder} CSV {column}", sum(float(r[column]) for r in rows), summary[key])
    return rows


def check_ui(result):
    from PySide6.QtWidgets import QApplication
    from bdsolar.ui import create_window

    app = QApplication.instance() or QApplication([])
    window = create_window()
    try:
        window.run_project(str(Path("dhaka.json").resolve()))
        require(window.worker.wait(30000), "desktop simulation timed out")
        app.processEvents()
        require(window.result.summary == result.summary, "desktop and API disagree")
        require(window.save_button.isEnabled(), "desktop export disabled")
    finally:
        require(window.close(), "desktop refused to close")
        app.processEvents()


def check_finance():
    import PySAM.Cashloan as model
    from bdsolar.finance import cashloan
    from bdsolar.financial_reporting import financial_report

    # Same representative-year fixture and absolute tolerance as test_optional.py.
    inputs = model.default("PVWattsResidential").export()
    inputs.pop("Outputs")
    inputs["Lifetime"]["system_use_lifetime_output"] = 0
    for key in ("gen", "annual_energy_value"):
        inputs["SystemOutput"].pop(key, None)
    years = int(inputs["FinancialParameters"]["analysis_period"])
    charges = inputs["ChargesByMonth"]
    charges["true_up_credits_ym"] = [[0] * 12] * (years + 1)
    charges["utility_bill_w_sys"] = [0] * (years + 1)
    charges["utility_bill_wo_sys"] = [0] + [100] * years
    values = [100] * years
    raw = cashloan(inputs, [1.0] * 8760, values)
    npv = raw["npv"]
    report = financial_report(raw, native_currency="USD", reporting_currency="USD",
                              analysis_period=len(values))
    json.dumps(report, allow_nan=False)
    require(report["metrics"]["npv"]["value"] == npv, "Reported USD NPV changed")
    require(math.isclose(npv, -20210.2844, abs_tol=0.1, rel_tol=0), f"Cashloan NPV {npv}")
    for length in (8759, 8784):
        try:
            cashloan(inputs, [1.0] * length, values)
        except ValueError as exc:
            require("8760" in str(exc), f"unexpected Cashloan error: {exc}")
        else:
            raise ValueError(f"Cashloan accepted {length} samples")


def check_geo():
    from bdsolar import assess_site

    for lat, lon, expected in (
        (23.8103, 90.4124, ["A"]), (23.8103, 90.4126, ["B"]),
        (23.8103, 90.4125, ["A", "B"]), (23, 90, []),
    ):
        site = assess_site(lat, lon, footprints="roofs.geojson")
        require(site.candidates == expected, f"roofs at {lat}, {lon}: {site.candidates}")


def check_weather(result):
    import xarray as xr
    import pyarrow.parquet as pq

    # Use weather ingested by the installed application, without provider calls.
    weather = result.intervals[["ghi", "dni", "dhi", "temp_air", "wind_speed"]]
    weather.to_parquet("weather.parquet", engine="pyarrow", index=False)
    restored = pq.read_table("weather.parquet").to_pandas()
    xr.testing.assert_identical(xr.Dataset.from_dataframe(weather.reset_index(drop=True)),
                                xr.Dataset.from_dataframe(restored))


def check_constraints(path):
    """Require one unconditional exact pin per line, never silently skip a pin."""
    pins = 0
    for number, line in enumerate(Path(path).read_text("utf-8-sig").splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"([\w.-]+)\s*==\s*([\w.+!-]+)", line)
        require(match, f"{path}:{number}: expected name==version")
        name, expected = match.groups()
        actual = metadata.version(name)
        print(f"Installed {name}=={actual}", flush=True)
        require(actual == expected, f"{name}: installed {actual}, expected {expected}")
        pins += 1
    require(pins, f"No exact pins in {path}")


def probe(profile, version, archive, digest, constraints=None):
    """Executed by the temporary interpreter from a copy outside the checkout."""
    prefix = Path(sys.prefix).resolve()
    require(prefix == Path("env").resolve() and sys.prefix != sys.base_prefix, "wrong venv")
    if constraints:
        check_constraints(constraints)
    dist = metadata.distribution("bd-solarpv")
    require(dist.name == "bd-solarpv" and dist.version == version,
            f"unexpected distribution {dist.name} {dist.version}")
    origin = json.loads(dist.read_text("direct_url.json") or "{}")
    url = urlsplit(origin["url"])
    require(url.scheme == "file" and Path(url2pathname(url.path)).samefile(archive),
            f"wrong installation source {url}")
    require(origin["archive_info"]["hashes"]["sha256"] == digest, "artifact digest mismatch")
    for name in ("bdsolar", "bdsolarpv"):
        location = Path(importlib.import_module(name).__file__).resolve()
        require(location.is_relative_to(prefix) and
                location == dist.locate_file(f"{name}/__init__.py").resolve(),
                f"unexpected {name} location {location}")
        print(name, location)
    import bdsolar
    from bdsolar.exports import verify_export

    require(bdsolar.__version__ == version, "bdsolar version mismatch")
    schema = dist.locate_file("bdsolar/scenario.schema.json")
    require(json.loads(schema.read_text("utf8")), "empty schema")
    entries = dist.entry_points.select(group="console_scripts", name="bdsolar")
    require([ep.value for ep in entries] == ["bdsolar.cli:main"], "wrong CLI entry point")

    result = bdsolar.simulate("dhaka.json", offline=True)
    editable = bdsolar.load_scenario("dhaka.json")
    editable.inputs["weather"]["file"] = str(Path("demo.csv").resolve())
    cached = bdsolar.cache_scenario(editable, "original-cache")
    cached = cached.parent.rename("snapshot") / cached.name
    replay = bdsolar.simulate(bdsolar.load_snapshot(cached), offline=True)
    require(replay.provenance["inputs"]["weather"]["file"] == result.provenance["weather_sha256"] + ".csv",
            "Snapshot retained a nonportable weather path")
    require(replay.summary == result.summary and replay.provenance["snapshot_sha256"] == cached.stem,
            "Installed snapshot replay differs from original")
    result.export("api")
    verify_export("api")
    Path("api.json").write_text(json.dumps(result.summary, allow_nan=False), encoding="utf8")
    # Exercise core first. Transitive imports are allowed in every profile.
    for extra, modules in OPTIONAL.items():
        if profile not in (extra, "all"):
            continue
        for module in modules:
            print("Importing", module, flush=True)
            importlib.import_module(module)
    if profile == "ui":
        check_ui(result)
    elif profile == "finance":
        check_finance()
    elif profile == "geo":
        check_geo()
    elif profile == "weather":
        check_weather(result)


def verify(profile, archive, version, work, constraints=None):
    require(not work.resolve().is_relative_to(ROOT), "choose a temporary directory outside the repository")
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith("PYTHON") and k.upper() not in
           {"VIRTUAL_ENV", "PIP_TARGET", "PIP_PREFIX", "PIP_USER", "PIP_NO_DEPS", "PIP_PYTHON"}}
    env.update(PYTHONNOUSERSITE="1", PYTHONSAFEPATH="1", QT_QPA_PLATFORM="offscreen",
               PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1")
    scripts = work / "env" / ("Scripts" if os.name == "nt" else "bin")
    python = scripts / ("python.exe" if os.name == "nt" else "python")
    cli = scripts / ("bdsolar.exe" if os.name == "nt" else "bdsolar")

    def run(*args, capture=False):
        print("Running", *args, flush=True)
        return subprocess.run(args, cwd=work, env=env, check=True, text=True,
                              stdout=subprocess.PIPE if capture else None).stdout

    run(sys.executable, "-I", "-m", "venv", "env")
    env["PATH"] = str(scripts) + os.pathsep + env.get("PATH", "")
    for fixture in ("dhaka.json", "demo.csv"):
        shutil.copyfile(ROOT / "examples" / fixture, work / fixture)
    if profile == "geo":
        shutil.copyfile(ROOT / "examples/roofs.geojson", work / "roofs.geojson")
    shutil.copyfile(__file__, work / "probe.py")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if archive.name.endswith(".tar.gz"):
        # A unique file URL prevents reuse of another run's locally built wheel.
        archive = shutil.copyfile(archive, work / archive.name)
    extra = "" if profile == "core" else f"[{profile}]"
    requirement = f"bd-solarpv{extra} @ {archive.as_uri()}"
    options = ["--constraint", constraints] if constraints else []
    run(python, "-I", "-m", "pip", "install", *options, requirement)
    run(python, "-I", "-m", "pip", "check")
    if constraints:
        run(python, "-I", "-m", "pip", "list", "--format=freeze")
    run(python, "-I", "probe.py", "--probe", profile, version, archive, digest,
        *([constraints] if constraints else []))
    run(cli, "--help")
    require(run(cli, "--version", capture=True).strip() == version, "CLI version mismatch")
    cli_summary = json.loads(run(cli, "run", "dhaka.json", "--offline", "--out", "cli", capture=True))
    api_summary = json.loads((work / "api.json").read_text("utf8"))
    cached = next((work / "snapshot").glob("*.json"))
    replay = json.loads(run(cli, "run", cached, "--snapshot", "--offline", capture=True))
    require(replay == api_summary, "Installed CLI snapshot differs from API")
    api_rows = check_exports(work / "api", api_summary)
    cli_rows = check_exports(work / "cli", cli_summary)
    marker = "export-manifest.json"
    require((work / "api" / marker).read_bytes() == (work / "cli" / marker).read_bytes(),
            "CLI and API export manifests differ")
    for key in EXPECTED:
        compare(f"CLI vs API {key}", cli_summary[key], api_summary[key])
    for i, (a, b) in enumerate(zip(api_rows, cli_rows, strict=True), 1):
        for key in ("hours", "poa_w_m2", "dc_w", "ac_w", "ac_kwh", "load_kwh"):
            compare(f"CLI vs API record {i} {key}", float(a[key]), float(b[key]))
    print(json.dumps(api_summary), flush=True)


def check_licenses(archive):
    """Compare archive notices and PEP 639 metadata with the checkout."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf8"))["project"]
    paths = project["license-files"]
    if archive.suffix == ".whl":
        with zipfile.ZipFile(archive) as package:
            metadata_path, = [p for p in package.namelist() if p.endswith(".dist-info/METADATA")]
            raw = package.read(metadata_path)
            prefix = metadata_path.removesuffix("METADATA") + "licenses/"
            notices = {p: package.read(prefix + p) for p in paths}
    else:
        with tarfile.open(archive) as package:
            prefix = archive.name.removesuffix(".tar.gz") + "/"
            raw = package.extractfile(prefix + "PKG-INFO").read()
            notices = {p: package.extractfile(prefix + p).read() for p in paths}
    info = BytesParser().parsebytes(raw, headersonly=True)
    require(tuple(map(int, info["Metadata-Version"].split("."))) >= (2, 4), "pre-PEP 639 metadata")
    require(sorted(info.get_all("License-File", [])) == sorted(paths), "License-File mismatch")
    require("License" not in info and "License-Expression" not in info, "unexpected blanket licence")
    for path, content in notices.items():
        require(content == (ROOT / path).read_bytes(), f"changed licence content in {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=["core", "all", *OPTIONAL])
    parser.add_argument("--dist-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--constraints", type=Path, help="File of exact name==version pins")
    args = parser.parse_args()
    subprocess.run([sys.executable, ROOT / "scripts/verify_docs.py",
                    "--dist-dir", args.dist_dir], check=True)
    if args.constraints:
        args.constraints = args.constraints.resolve()
        if not args.constraints.is_file():
            parser.error(f"Missing constraints file: {args.constraints}")
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf8"))["project"]["version"]
    failed = False
    for pattern in ("*.whl", "*.tar.gz"):
        label = f"{platform.system()} {args.profile} {pattern}"
        try:
            matches = list(args.dist_dir.resolve().glob(pattern))
            require(len(matches) == 1, f"expected one {pattern} in {args.dist_dir}, found {matches}")
            archive = matches[0]
            label = f"{platform.system()} {args.profile} {archive.name}"
            print(f"Verifying {label}", flush=True)
            check_licenses(archive)
            with tempfile.TemporaryDirectory(prefix="bdsolar-") as directory:
                verify(args.profile, archive, version, Path(directory), args.constraints)
            print(f"PASS {label}", flush=True)
        except Exception as exc:
            failed = True
            print(f"FAIL {label}: {exc}", file=sys.stderr, flush=True)
    return int(failed)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--probe"]:
        probe(*sys.argv[2:])
    else:
        sys.exit(main())
