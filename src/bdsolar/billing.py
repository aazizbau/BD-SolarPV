"""Interval energy accounting and illustrative flat-rate comparisons."""


def balance(frame, rates):
    if "load_kwh" not in frame:
        if rates is not None:
            raise ValueError("Rates require interval load_kwh")
        return {"billing": "unavailable"}
    frame["self_use_kwh"] = frame.ac_kwh.clip(upper=frame.load_kwh)
    frame["import_kwh"] = frame.load_kwh - frame.self_use_kwh
    frame["export_kwh"] = frame.ac_kwh - frame.self_use_kwh
    totals = {k: float(frame[k].sum()) for k in
              ("load_kwh", "self_use_kwh", "import_kwh", "export_kwh")}
    if rates is None:
        return dict(totals, billing="unavailable")
    before = totals["load_kwh"] * rates["import_bdt_kwh"]
    after = (totals["import_kwh"] * rates["import_bdt_kwh"]
             - totals["export_kwh"] * rates["export_bdt_kwh"])
    return dict(totals, billing="illustrative_flat_rates", before_bdt=before,
                after_bdt=after, savings_bdt=before - after)
