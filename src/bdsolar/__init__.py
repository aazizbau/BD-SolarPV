"""Public API for Bangladesh rooftop solar screening."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("bd-solarpv")
except PackageNotFoundError:
    __version__ = "0.3.0.dev0"

from .api import assess_site, simulate, sweep
from .cache import cache_scenario, load_snapshot
from .atlas import rank_districts
from .schemas import Result, Scenario, SiteAssessment, load_scenario

__all__ = [
    "cache_scenario", "assess_site", "simulate", "sweep", "rank_districts", "Result",
    "Scenario", "SiteAssessment", "load_scenario", "load_snapshot", "__version__",
]
