"""District identity, eligibility and relative-score regressions."""

import json
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bdsolar import rank_districts
from bdsolar.cli import main


DEMO = Path(__file__).resolve().parents[1] / "examples/districts.csv"


def districts(**columns):
    frame = pd.read_csv(DEMO)
    for key, values in columns.items():
        frame[key] = values
    return frame


@pytest.mark.parametrize("columns", [
    pytest.param(dict(district=["A", " A", "C"]), id="padded-duplicate"),
    pytest.param(dict(year="bogus"), id="arbitrary-year"),
    pytest.param(dict(coverage=True), id="boolean-coverage"),
    pytest.param(dict(scenario="   "), id="blank-scenario"),
])
def test_audit_defects(columns):
    with pytest.raises(ValueError):
        rank_districts(districts(**columns))


def as_csv(frame, tmp_path):
    path = tmp_path / "districts.csv"
    frame.to_csv(path, index=False)
    return path


@pytest.mark.parametrize("codes", [
    ["01", "02", "03"], ["ঢাকা", "খুলনা", "সিলেট"], ["NA", "01", "1"],
])
@pytest.mark.parametrize("years,expected", [
    ([2025, "2025", np.int64(2025)], 2025), (["TMY", "tmy", "Tmy"], "TMY"),
])
def test_identity_roundtrip(tmp_path, codes, years, expected):
    frame = districts(district=codes, year=years, scenario="01")
    before = frame.copy(deep=True)
    ranked = rank_districts(frame)
    assert ranked.district.tolist() == codes
    assert ranked.year.tolist() == [expected] * 3
    assert ranked.scenario.tolist() == ["01"] * 3
    pd.testing.assert_frame_equal(ranked, rank_districts(as_csv(frame, tmp_path)))
    pd.testing.assert_frame_equal(frame, before)


@pytest.mark.parametrize("column,values", [
    ("district", ["A", code, "C"]) for code in
    [None, "", " ", " B", "B ", "A", "a", True, np.bool_(False)]
] + [
    ("district", ["É", "E\u0301", "C"]),
    ("district", [1, "1", "2"]),
    ("scenario", ["dry", "wet", "dry"]),
    ("year", [2025, 2024, 2025]),
    ("year", ["TMY", 2025, "TMY"]),
] + [
    ("scenario", item) for item in [None, "", " ", True, np.bool_(False)]
] + [
    ("year", item) for item in [None, "", "bogus", "0000", "999", 10000, True,
                               np.bool_(True), 2025.5, "2025.0", "2025-01", "TMYx"]
])
def test_bad_identity(tmp_path, column, values):
    frame = districts(**{column: values})
    before = frame.copy(deep=True)
    for source in (frame, as_csv(frame, tmp_path)):
        with pytest.raises(ValueError):
            rank_districts(source)
    pd.testing.assert_frame_equal(frame, before)


@pytest.mark.parametrize("column", ["coverage", "reference_yield"])
@pytest.mark.parametrize("bad", [True, False, np.bool_(True), np.inf, -np.inf,
                                 "inf", "bad", " ", "-0.1", -1])
def test_invalid_numbers_even_in_excluded_rows(tmp_path, column, bad):
    frame = districts(**{column: pd.Series([1, 1, bad], dtype=object)})
    for source in (frame, as_csv(frame, tmp_path)):
        with pytest.raises(ValueError, match=column):
            rank_districts(source)


@pytest.mark.parametrize("bad", [-0.01, 1.01, "1.01", True, np.bool_(False),
                                 np.inf, -np.inf, "bad", None, np.nan, pd.NA,
                                 Decimal("NaN"), "-1e-500", "1.0000000000000001"])
def test_bad_threshold(bad):
    with pytest.raises(ValueError):
        rank_districts(DEMO, min_coverage=bad)


def test_excess_coverage(tmp_path):
    frame = districts(coverage=[1, "1.01", 0])
    for source in (frame, as_csv(frame, tmp_path)):
        with pytest.raises(ValueError):
            rank_districts(source)


@pytest.mark.parametrize("missing", [np.nan, None, pd.NA, ""])
def test_missing(tmp_path, missing):
    frame = districts(coverage=[1, missing, 1], reference_yield=[0, 12, missing])
    for source in (frame, as_csv(frame, tmp_path)):
        result = rank_districts(source, min_coverage=0)
        assert result.ranked_count.tolist() == [1] * 3
        assert result["rank"].iloc[0] == 1
        assert result["rank"].iloc[1:].isna().all()
        assert result.score.isna().all()


@pytest.mark.parametrize("threshold,count", [(0, 2), (0.9, 2), (0.90001, 1), (1, 1)])
def test_threshold(threshold, count):
    ranked = rank_districts(districts(coverage=[0.9, 1, 0]), min_coverage=threshold)
    assert ranked.ranked_count.eq(count).all()
    assert ranked["rank"].count() == count
    assert pd.isna(ranked.set_index("district").loc["C", "rank"])


def test_all_excluded():
    result = rank_districts(districts(coverage=[0, 0.89, 0.5]))
    assert len(result) == 3 and result.ranked_count.eq(0).all()
    assert result[["rank", "score"]].isna().all().all()


@pytest.mark.parametrize("metric", ["reference_yield", "rooftop_yield", "capacity_mwp", "energy_gwh"])
def test_metric_ranks(metric):
    frame = districts(coverage="1", **{metric: ["0", "10", "10"]})
    ranked = rank_districts(frame, metric.replace("_", "-"))
    assert ranked.district.tolist() == ["B", "C", "A"]
    assert ranked["rank"].tolist() == [1.5, 1.5, 3]
    assert ranked.score.tolist() == [75, 75, 0]


@pytest.mark.parametrize("changes", [
    dict(year="bogus"), dict(district=["A", " A", "C"]), dict(scenario=" "),
    dict(coverage=True), dict(reference_yield="inf"),
])
def test_cli_invalid(changes, tmp_path, capsys):
    path = as_csv(districts(**changes), tmp_path)
    assert main(["district", "rank", str(path)]) == 2
    out, err = capsys.readouterr()
    assert not out and "Traceback" not in err
    error = json.loads(err)
    assert error["error"] == "invalid_input" and error["message"]


def test_cli_example(capsys):
    assert main(["district", "rank", str(DEMO)]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["district"], r["rank"], r["score"]) for r in rows] == [
        ("A", 1, 100), ("B", 2, 0), ("C", None, None),
    ]


@pytest.mark.parametrize("bad", ["True", "NaN", "inf", "1.0000000000000001"])
def test_cli_threshold(bad, capsys):
    assert main(["district", "rank", str(DEMO), "--min-coverage", bad]) == 2
    out, err = capsys.readouterr()
    assert not out and json.loads(err)["error"] == "invalid_input"
