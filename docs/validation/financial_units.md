# Cashloan units and financial reporting

## Step 1.5.3B verification record

Maintainer-provided [CI results](https://github.com/aazizbau/BD-SolarPV/actions/runs/51566801972)
for `78fec0c0c000e681b50db44c51e45707842d9d82` report 17 successful jobs
and 34 independent installations. Each expanded environment passed 613
tests. Each core environment passed 576 with 37 expected optional skips.
All 34 Dhaka simulation summaries were identical.

## Reporting scope

Step 1.5.3B covers saved USD-native Cashloan dictionaries. The optional
finance extra runs the engine. Reading results needs only core dependencies.
The raw adapter still returns the original PySAM fields, including NaN.

## Unit contract

Checked against installed PySAM 8.0.0 group descriptors and the official
[Cashloan module documentation](https://nrel-pysam.readthedocs.io/en/main/modules/Cashloan.html)
(Outputs, SystemCosts, SystemOutput and FinancialParameters). Dollar inputs
in this contract mean USD. Callers must establish that basis before reporting.

| Output | Native | Report and interpretation |
| --- | --- | --- |
| npv | USD | USD or BDT at time zero, discounted net present value |
| irr | % | Internal rate of return in percentage points, 15 means a fraction of 0.15 |
| payback | years | Simple recovery time using undiscounted amounts |
| discounted_payback | years | Recovery time using discounted amounts |
| lcoe_nom | US cents/kWh | USD/kWh or BDT/kWh in nominal (current) prices |
| lcoe_real | US cents/kWh | USD/kWh or BDT/kWh in real (constant purchasing power) prices |
| cf_energy_value | USD | Electricity savings per year in reporting currency |
| cf_after_tax_cash_flow | USD | Signed after-tax amount per year in reporting currency |
| cf_energy_net | kWh | Annual net generation in kWh |

Annual lists contain N + 1 elements. Index zero is the initial period,
including any initial investment. Indices 1 through N are operating years.
The adapter takes N annual benefits and supplies the initial zero for
annual_energy_value (USD). Generation inputs are hourly kW. A year-zero
cash flow can be negative even when the energy placeholder is zero.

| Model input | Native cost basis |
| --- | --- |
| total_installed_cost | One-time USD |
| om_fixed | USD/year |
| om_capacity | USD/kW of capacity for annual O&M |
| om_production | USD/MWh produced, with 1 MWh equal to 1,000 kWh |
| O&M escalation | Percent per year |

Use the original model's schedule, escalation and inflation assumptions
when describing annual money. A discounted present value differs from
an annual payment. FX changes neither the price year nor the inflation
basis. The report carries the supplied base year and price basis, with
null for unknown metadata. Pass the engine version that generated the
data, since today's installed version may differ.

## Example

```python
import json
from bdsolar.financial_reporting import ExchangeRate, financial_report

raw = dict(npv=10000, lcoe_nom=5, lcoe_real=4, irr=15, payback=6,
           discounted_payback=float("nan"))
report = financial_report(
    raw, native_currency="USD", reporting_currency="BDT", analysis_period=25,
    exchange_rate=ExchangeRate(120, "2026-01-01", "Illustrative assumption"),
    base_year=2026, price_basis="Nominal annual cash flows",
    assumptions=("Synthetic example",),
)
print(json.dumps(report, allow_nan=False, indent=2))
usd = financial_report(raw, native_currency="USD", reporting_currency="USD",
                       analysis_period=25)
```

For a real run pass the dictionary returned by `cashloan` and supply
`engine_version=PySAM.__version__` at execution time. No rate applies to USD
reporting. BDT reporting requires a positive finite BDT-per-USD rate R,
an ISO effective date and a source or explicit assumption. One rate applies
to every year. No live lookup or automatic input scaling takes place.

* USD amounts × R give BDT. At R = 120, ±10,000 USD gives ±1,200,000 BDT.
* Native LCOE ÷ 100 gives USD/kWh. Multiply by R for BDT/kWh.
  Nominal 5 and real 4 give 0.05 and 0.04 USD/kWh, then 6 and 4.8 BDT/kWh.
* IRR stays 15%, simple payback stays six years and generation stays in kWh.
  Round only for display.

Convert BDT costs, bills, benefits, monetary caps and unit prices to the
appropriate USD scales **before** running this model. For amounts in BDT
divide by R to obtain USD. Check each descriptor separately. The reporter
cannot verify a caller's currency declaration. It does not annualize the
Dhaka example. FX alone leaves US taxes, incentives, financing and regulation
unchanged. Bangladesh financial accuracy remains unverified.

## Availability and verification

Each metric carries value, native_unit, unit, status and reason. A finite
zero is available. An absent key is missing. NaN for IRR or either payback
means unavailable with a null value. It establishes no lifetime bound.
Other supplied nonfinite results, invalid shapes, booleans and conversion
overflow raise ValueError before export. Unknown fields are omitted.

The 25-year residential case with 100 USD annual savings and 100% debt
has undefined IRR and both paybacks. With zero debt and 4,000 USD annual
savings, PySAM 8.0.0 returned 14.17085865% IRR and simple and discounted
paybacks of 6.75634 and 10.96311 years. Scaling installation cost, O&M,
depreciation cost basis, incentives and caps, bills and benefits by 120
scaled NPV, both LCOEs and both monetary series by 120. Zero monthly and
hourly charges and credits stayed zero. Generation, IRR and recovery times
were invariant within test tolerances. Incentives are inactive and caps
do not bind. This check makes no scaling guarantee for other tax schedules,
thresholds or rounding rules.

Run from the repository root with dev and finance extras installed.

```sh
python -m pytest -q -rs tests/test_financial_reporting.py tests/test_finance_regression.py tests/test_finance_reconciliation.py
python -m pytest -q -rs tests/test_billing.py tests/test_energy_balance.py
python -m pytest -q -rs
python -m build --outdir dist/financial
python scripts/verify_install.py --profile finance --dist-dir dist/financial
python scripts/verify_install.py --profile core --dist-dir dist/financial
```
