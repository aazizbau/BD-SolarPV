import os
from pathlib import Path

import pytest

from bdsolar import simulate
from bdsolar.finance import cashloan

DEMO = Path(__file__).resolve().parents[1] / "examples/dhaka.json"


def test_cashloan():
    module = pytest.importorskip("PySAM.Cashloan")
    inputs = module.default("PVWattsResidential").export()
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
    result = cashloan(inputs, [1.0] * 8760, values)
    assert result["npv"] == pytest.approx(-20210.2844, abs=0.1)  # PySAM 8.0 residential fixture
    with pytest.raises(ValueError, match="8760"):
        cashloan(inputs, [1.0] * 8784, values)


def test_desktop():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from bdsolar.ui import create_window

    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = create_window()
    window.run_project(str(DEMO))
    assert window.worker.wait(30000)
    app.processEvents()
    assert window.result.summary == simulate(DEMO).summary
    assert window.save_button.isEnabled()
    window.close()
