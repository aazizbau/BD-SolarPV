"""Command-line client. Analysis output is JSON or CSV on stdout."""

import argparse
from dataclasses import asdict
import json
import sys

import yaml

from . import __version__, assess_site, cache_scenario, rank_districts, simulate, sweep
from .cache import load_snapshot
from .geo import FootprintDependencyError


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, json.dumps({"error": "usage", "message": message}) + "\n")


def parser():
    root = Parser(prog="bdsolar", description="Bangladesh rooftop PV screening")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Simulate a local project")
    run.add_argument("project")
    run.add_argument("--out")
    run.add_argument("--offline", action="store_true", default=True)
    run.add_argument("--snapshot", action="store_true", help="Verify cached scenario and CSV hashes")
    cache = commands.add_parser("cache", help="Snapshot a project and its weather")
    cache.add_argument("project")
    cache.add_argument("--out", required=True)
    compare = commands.add_parser("sweep", help="Compare panel tilts")
    compare.add_argument("project")
    compare.add_argument("--tilts", type=float, nargs="+", required=True)
    site = commands.add_parser("site", help="Check a coordinate against local inputs")
    site.add_argument("--lat", required=True)
    site.add_argument("--lon", required=True)
    site.add_argument("--data", help="Local scenario file")
    site.add_argument("--footprints", help="WGS84 GeoJSON file")
    site.add_argument("--format", choices=["json"], default="json")
    district = commands.add_parser("district").add_subparsers(required=True, dest="action")
    rank = district.add_parser("rank", help="Rank a district CSV")
    rank.add_argument("data")
    rank.add_argument("--metric", default="reference-yield")
    # Let rank_districts validate the original token before float rounding.
    rank.add_argument("--min-coverage", default=0.9)
    rank.add_argument("--format", choices=["json", "csv"], default="json")
    commands.add_parser("ui", help="Open the optional Qt desktop app")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "ui":
            from .ui import launch
            return launch()
        if args.command == "run":
            project = load_snapshot(args.project) if args.snapshot else args.project
            result = simulate(project, offline=args.offline)
            if args.out:
                result.export(args.out)
            payload = result.summary
        elif args.command == "cache":
            payload = {"project": str(cache_scenario(args.project, args.out))}
        elif args.command == "site":
            # Convert here so invalid coordinate tokens use the data error contract.
            payload = asdict(assess_site(float(args.lat), float(args.lon), args.data,
                                         footprints=args.footprints))
        elif args.command == "sweep":
            payload = sweep(args.project, args.tilts)
        else:
            table = rank_districts(args.data, args.metric, args.min_coverage)
            print(table.to_csv(index=False) if args.format == "csv"
                  else table.to_json(orient="records"), end="\n" if args.format == "json" else "")
            return 0
        print(json.dumps(payload, allow_nan=False))
        return 0
    except FootprintDependencyError as exc:
        code, category, detail = 3, "dependency", str(exc)
    except RuntimeError as exc:
        if args.command != "ui" or not isinstance(exc.__cause__, ImportError):
            raise
        code, category, detail = 3, "dependency", str(exc)
    except (OSError, ValueError, KeyError, TypeError, IndexError, yaml.YAMLError) as exc:
        code, category, detail = 2, "invalid_input", str(exc)
    print(json.dumps({"error": category, "message": detail}), file=sys.stderr)
    return code
