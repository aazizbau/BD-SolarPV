"""Optional low-level PySAM bridge. Callers supply a complete Cashloan model."""

import numpy as np


def cashloan(model_inputs: dict, hourly_ac_kw, annual_bill_differences) -> dict:
    """Use one non-leap representative year and reconciled yearly bill differences.

    Currency, tax, debt and degradation assumptions belong to the calling model.
    No tariff, incentives or settlement payments are added by this adapter.
    """
    try:
        import PySAM.Cashloan as Cashloan
    except ImportError as exc:
        raise RuntimeError("Install bd-solarpv[finance] for Cashloan") from exc

    gen = np.asarray(hourly_ac_kw, dtype=float)
    values = np.asarray(annual_bill_differences, dtype=float)
    years = model_inputs["FinancialParameters"]["analysis_period"]
    if gen.shape != (8760,) or not np.isfinite(gen).all() or (gen < 0).any():
        raise ValueError("Cashloan requires exactly 8760 nonnegative hourly kW samples")
    if values.shape != (years,) or not np.isfinite(values).all():
        raise ValueError("Provide one finite bill difference per analysis year")
    if model_inputs.get("Lifetime", {}).get("system_use_lifetime_output", 0):
        raise ValueError("Lifetime generation is unsupported in representative-year mode")
    if {"gen", "annual_energy_value"} & model_inputs.get("SystemOutput", {}).keys():
        raise ValueError("Pass generation and bill differences only once")
    model = Cashloan.new()
    model.assign(model_inputs)
    model.SystemOutput.gen = gen.tolist()
    model.SystemOutput.annual_energy_value = [0.0, *values.tolist()]
    model.execute()
    return model.Outputs.export()
