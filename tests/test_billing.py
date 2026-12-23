"""Flat illustrative prices, numerical safety and the offline export contract."""

from decimal import Decimal
import json
from pathlib import Path
from random import Random

import pandas as pd
import pytest

from bdsolar import simulate
from bdsolar.billing import balance
from bdsolar.cli import main


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def rates(buy, sell):
    return {"import_bdt_kwh": buy, "export_bdt_kwh": sell}


def test_reference_bill():
    data = pd.DataFrame({"ac_kwh": [0, 5, 2], "load_kwh": [3, 1, 2]})
    totals = balance(data, rates(10, 3))
    assert data.ac_kwh.sum() == 7
    assert totals == dict(load_kwh=6, self_use_kwh=3, import_kwh=3, export_kwh=4,
                          before_bdt=60, after_bdt=18, savings_bdt=42,
                          billing="illustrative_flat_rates")


@pytest.mark.parametrize("buy,sell,before,after,saved", [
    (0, 3, 0, -12, 12), (10, 0, 60, 30, 30), (0, 0, 0, 0, 0),
    (5, 5, 30, -5, 35), (2, 7, 12, -22, 34),
    (0.125, 0.075, 0.75, 0.075, 0.675),
])
def test_tariffs(buy, sell, before, after, saved):
    data = pd.DataFrame({"ac_kwh": [0, 5, 2], "load_kwh": [3, 1, 2]})
    bill = balance(data, rates(buy, sell))
    assert (bill["before_bdt"], bill["after_bdt"], bill["savings_bdt"]) == pytest.approx(
        (before, after, saved), abs=1e-12, rel=1e-12
    )


def test_unavailable():
    data = pd.DataFrame({"ac_kwh": [3.0]})
    assert balance(data, None) == {"billing": "unavailable"}
    with pytest.raises(ValueError, match="load_kwh"):
        balance(data, rates(0, 0))
    data["load_kwh"] = [1.0]
    assert balance(data, None) == dict(billing="unavailable", load_kwh=1,
                                      self_use_kwh=1, import_kwh=0, export_kwh=2)


@pytest.mark.parametrize("bad", [-1, True, "5", None, float("nan"), float("inf"), 10**400])
@pytest.mark.parametrize("key", ["import_bdt_kwh", "export_bdt_kwh"])
def test_invalid_rate(key, bad):
    prices = rates(1, 1)
    prices[key] = bad
    with pytest.raises(ValueError, match=key):
        balance(pd.DataFrame({"ac_kwh": [1.0], "load_kwh": [2.0]}), prices)


@pytest.mark.parametrize("pv,load,buy,sell,field", [
    (0, 1e308, 10, 0, "before_bdt"),
    (1e308, 0, 0, 10, "credit"),
    (1.5e308, 7.5e307, 2, 2, "savings_bdt"),
])
def test_monetary_overflow(pv, load, buy, sell, field):
    with pytest.raises(ValueError, match=field):
        balance(pd.DataFrame({"ac_kwh": [pv], "load_kwh": [load]}), rates(buy, sell))


def test_large_finite_bill():
    bill = balance(pd.DataFrame({"ac_kwh": [1.0], "load_kwh": [1e308]}), rates(1, 0))
    assert bill["before_bdt"] == bill["after_bdt"] == 1e308
    assert bill["savings_bdt"] == 1.0


def test_seeded_decimal_bills():
    rng = Random(2026151)
    for _ in range(40):
        buy, sell = (Decimal(rng.randrange(2000)) / 100 for _ in range(2))
        pairs = [(Decimal(rng.randrange(10000)) / 100, Decimal(rng.randrange(10000)) / 100)
                 for _ in range(rng.randint(1, 50))]
        frame = pd.DataFrame(pairs, columns=["ac_kwh", "load_kwh"], dtype=float)
        actual = balance(frame, rates(float(buy), float(sell)))
        before = sum(load * buy for _, load in pairs)
        after = sum((load - g) * (buy if load >= g else sell) for g, load in pairs)
        saved = sum(min(load, g) * buy + max(g - load, 0) * sell for g, load in pairs)
        assert saved == before - after
        for key, expected in zip(("before_bdt", "after_bdt", "savings_bdt"),
                                 (before, after, saved), strict=True):
            assert actual[key] == pytest.approx(float(expected), rel=1e-12, abs=1e-9)


def project(tmp_path, loads, prices):
    scenario = json.loads((EXAMPLES / "dhaka.json").read_text("utf8"))
    data = pd.read_csv(EXAMPLES / "demo.csv").iloc[:len(loads)].copy()
    data["load_kwh"] = loads
    data.to_csv(tmp_path / "demo.csv", index=False)
    scenario["rates"] = prices
    path = tmp_path / "project.json"
    path.write_text(json.dumps(scenario), encoding="utf8")
    return path


@pytest.mark.parametrize("loads,prices,reason", [
    ([1e308], rates(10, 3), "before_bdt"),
    ([1e308, 1e308], rates(0, 0), "load_kwh"),
    ([0, 0], rates(0, 1e308), "credit"),
    ([-1], rates(1, 0), "load_kwh"),
    (["inf"], rates(1, 0), "load_kwh"),
    ([1], rates(-1, 0), "import_bdt_kwh"),
    ([1], rates(1, True), "export_bdt_kwh"),
    ([1], rates(10**400, 0), "import_bdt_kwh"),
    ([1], rates(float("nan"), 0), "JSON"),
])
def test_invalid_no_exports(tmp_path, capsys, loads, prices, reason):
    source = project(tmp_path, loads, prices)
    existing = tmp_path / "valid"
    simulate(EXAMPLES / "dhaka.json").export(existing)
    original = {p.name: p.read_bytes() for p in existing.iterdir()}
    with pytest.raises(ValueError, match=reason):
        simulate(source)
    fresh = tmp_path / "new"
    for folder in (existing, fresh):
        assert main(["run", str(source), "--offline", "--out", str(folder)]) == 2
        response = capsys.readouterr()
        assert response.out == ""
        error = json.loads(response.err, parse_constant=pytest.fail)
        assert error["error"] == "invalid_input" and reason in error["message"]
        assert "Infinity" not in response.err and "NaN" not in response.err
    assert not fresh.exists()
    assert original == {p.name: p.read_bytes() for p in existing.iterdir()}


@pytest.mark.parametrize("value", [2**62, 2**63, 10**20])
def test_large_integer_exports(tmp_path, capsys, value):
    source = project(tmp_path, [value, value], rates(1, 0))
    directory = tmp_path / "out"
    assert main(["run", str(source), "--out", str(directory)]) == 0
    summary = json.loads(capsys.readouterr().out, parse_constant=pytest.fail)
    assert summary == simulate(source).summary
    assert summary["before_bdt"] == summary["load_kwh"] == 2 * value
    assert json.loads((directory / "summary.json").read_text()) == summary
    assert pd.read_csv(directory / "intervals.csv").load_kwh.astype(float).tolist() == [value, value]


@pytest.mark.parametrize("field", ["summary", "provenance"])
def test_export_validates_json_before_writing(tmp_path, field):
    result = simulate(EXAMPLES / "dhaka.json")
    getattr(result, field)["invalid"] = float("inf")
    target = tmp_path / "existing"
    target.mkdir()
    sentinel = target / "intervals.csv"
    sentinel.write_bytes(b"previous export")
    with pytest.raises(ValueError):
        result.export(target)
    assert list(target.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"previous export"
