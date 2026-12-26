# Independent Cashloan benefit regression

[Step 1.5.2 tests](../../tests/test_finance_regression.py) exercise the
existing [Cashloan adapter](../../src/bdsolar/finance.py) with NREL-PySAM
8.0.0. They test how a known change in annual benefits affects NPV. They
do not independently validate the absolute cost, tax, financing or incentive
calculations inside Cashloan. All amounts are synthetic. The assumptions
do not represent verified Bangladesh financial or regulatory conditions.

[Step 1.5.2 run 51328302981](https://github.com/aazizbau/BD-SolarPV/actions/runs/51328302981)
at `f6712520c4413e51f79d4bccb0685b5932ce70b0` passed all 17 jobs and
34 independent installations. Expanded jobs passed 452 tests. Core jobs
passed 420 with 32 expected skips. All eight sensitivity schedules agreed
with independent calculations. Maximum absolute incremental NPV error was
approximately 9.3e−12. These counts precede the
[annual reconciliation checks](financial_reconciliation.md).

## Controlled residential case

The [fixture provenance review](../licensing/pysam_fixture_provenance.md)
distinguishes the raw preset, the SAM runtime defaults and the configured
test case. Preserve both upstream BSD notices when redistributing the fixture.

The original [optional test](../../tests/test_optional.py) and installed
finance probe retain their PVWattsResidential baseline. The new tests
construct fresh dictionaries without calling the preset. For the 100-unit
case, the 147 group fields in the configured PySAM 8.0.0 input dictionary
matched the explicit fixture after omitting empty groups and normalizing
lists and tuples. The adapter supplies generation and annual value separately.

| Input | Controlled value |
|---|---|
| Analysis | 25 years, residential market, 8 kW nameplate |
| Generation | 1 kW AC for each of 8,760 hourly samples, 8,760 kWh/year, representative-year mode, zero degradation |
| Installed cost | 25,281.8 synthetic monetary units |
| Financing | 100% debt, 7% loan rate, 25-year mortgage-style loan |
| Inflation and real discount | 2.5% and 6.4% annually |
| Tax inputs | Federal 15%, state 7%, property tax 0%, assessed basis 100% with zero decline |
| Depreciation | Enabled two-row preset basis matrix with installed cost in row 1 and zero cost in row 2 |
| Other costs | Zero insurance and salvage. Capacity O&M 30 per kW in year 1, giving 240. Year 2 is 246 after inflation. Fixed and production O&M and all additional O&M escalation rates are zero. |
| Incentives | All investment, production and capacity incentive amounts and percentages zero. Caps, tax flags and basis flags are explicit in the fixture. |
| Annual values | End-of-year nominal benefits. No additional utility rate escalation. The adapter prepends one zero. |
| Utility bills | Year zero is zero. For benefit B, without-system bill = max(B, 0) and with-system bill = max(−B, 0). Their difference equals B. |
| Settlement | True-up credits zero for 26 rows × 12 months. Other monthly charge and credit placeholders zero. |

The hourly profile is synthetic and deliberately constant. The two-hour
Dhaka example and its illustrative BDT bills are independent of this test.

## Independent mathematics

Cashloan accepts rates in percent. In fractional units, a real discount
rate d and inflation i imply a nominal growth factor of (1+d)(1+i).
Thus r = 1.064 × 1.025 − 1 = 0.0906, or **9.06%**.

A nominal payment B received at the end of year t is worth B/(1+r)^t
at year zero. Holding the other cash flows fixed, the independent
reference change from the no-benefit case is

```text
ΔNPV = Σ[t=1..25] B_t / (1+r)^t
```

For a level payment B, set q = 1/(1+r). Subtracting q times the sum
from itself cancels all intermediate terms, leaving B(q − q^(n+1)).
Division by 1−q gives the ordinary annuity formula

```text
PV = B × (1 − (1+r)^(-n)) / r     for r ≠ 0
PV = n × B                         for r = 0
```

For B = 100, the 50-digit Decimal sum gives
977.50186350616685362824646580710767883731437966283 to the precision
shown by the annuity calculation. Both methods agree within 1e−44.
At zero discount both return 2,500. The zero-rate check is analytical.
Neither calculation uses a Cashloan output. Only the observed change
subtracts the model's zero-benefit NPV.

## Observations on Windows CPython 3.12.16

All 30 new checks passed with PySAM installed. The full development suite
passed 452 tests. The isolated minimum-core run passed 420 and skipped
32 (29 Cashloan cases and three existing optional tests), with one pandas
warning about missing PyArrow. Fresh finance installations passed the
existing Cashloan smoke check for both the wheel and the source archive.

Each row uses reconciled bills. Errors compare the observed binary64
difference to the high-precision reference before display rounding.

| Benefit schedule | Observed NPV | Expected ΔNPV | Observed ΔNPV | Absolute error |
|---|---:|---:|---:|---:|
| 0 annually | −21187.786244045474 | 0 | 0 | 0 |
| 50 annually | −20699.035312292388 | 488.7509317530834 | 488.75093175308575 | 2.325e−12 |
| 100 annually | −20210.284380539302 | 977.5018635061669 | 977.5018635061715 | 4.650e−12 |
| 200 annually | −19232.78251703313 | 1955.0037270123337 | 1955.003727012343 | 9.299e−12 |
| 100 in year 1 only | −21096.0935977957 | 91.69264624977077 | 91.69264624977222 | 1.456e−12 |
| 100 in year 25 only | −21176.347912879126 | 11.43833116634128 | 11.43833116634778 | 6.497e−12 |
| 10, 20, …, 250 | −20326.742918238306 | 861.0433258071672 | 861.043325807168 | 7.910e−13 |
| −10 annually | −21285.536430396085 | −97.7501863506167 | −97.75018635061133 | 5.356e−12 |

The year-1 payment is 100/1.0906. The year-25 payment is
100/1.0906^25. Their distinct values detect a timing shift. The tests
also check all 26 entries of the value array and the change in after-tax
cash flow, including the zero at index 0.

### Historical totals and reconciliation

The [audit](../audits/01_codebase_audit.md) held the annual bill difference
at 100 when testing annual values 0, 100 and 200. Replaying those cases
gave −21187.786244, −20210.284381 and −19232.782517 to six decimal places,
respectively. Annual value 100 with bill difference 0 also gave
−20210.284381. The totals matched the corresponding reconciled cases.
No second benefit appeared from the bill arrays in this configuration.
These historical mismatch observations describe the original adapter and
raw PySAM 8.0.0. Since Step 1.5.3A, conflicting inputs must raise ValueError.
The tests retain the NPV assertions with matched annual values and bills.

### Acceptance criteria

The historical totals use 1e−6 absolute tolerance and zero relative
tolerance for six-place audit rounding. The original preset test keeps
its 0.1 tolerance. Incremental NPV uses 1e−8 absolute or 1e−12 relative,
whichever is larger. Subtraction of totals around 20,000 loses some
precision, particularly for a small late payment. Annual cash-flow changes
use 1e−9 absolute or 1e−12 relative because they involve fewer operations.
These margins allow floating-point variation while remaining far below
the effect of shifting a 100-unit payment by a year. Input timing and
representative-year energy are checked exactly.

## Native outputs and validation

Installed PySAM descriptors label energy value, after-tax cash flow and
NPV in dollars, IRR in percent, paybacks in years and LCOE in cents/kWh.
The fixture uses these native scales without currency conversion.

| Annual benefit 100 | Observed output |
|---|---|
| NPV | −20210.284380539302 |
| Nominal LCOE | 24.743656765492016 cents/kWh |
| Real LCOE | 19.645742570335702 cents/kWh |
| IRR, simple payback, discounted payback | Each returned NaN, unavailable for this case |
| Annual cash flows | 26 entries including year zero. First operating year has 8,760 kWh, energy value 100 and after-tax cash flow −1938.6867372694235. |

The adapter returns raw values. Undefined metrics are neither zero nor
valid strict JSON numbers. Use the separate [financial report](financial_units.md)
for availability, strict JSON output, units and currency conversion.

Tests reject 8,759 and 8,784 samples, negative or nonfinite generation,
incorrect dimensions, short, long or nonfinite benefit vectors, lifetime
mode and duplicate generation or benefit fields. Negative benefits remain
valid. Tests compare caller inputs with a deep snapshot and repeat the run
with an independent copy to check reproducibility.

## Reproduction

Use a Python 3.12 environment with the finance extra. To reproduce the
recorded version, install the specified PySAM release.

```sh
python -m pip install -e ".[dev,finance]" "NREL-PySAM==8.0.0"
python -m pytest -q -rs tests/test_finance_regression.py tests/test_optional.py
python -m pytest -q -rs tests/test_energy_balance.py tests/test_billing.py
python -m pytest -q -rs
python -m build
python scripts/verify_install.py --profile finance
```

The independent Decimal check also runs in core environments. The adapter
tests skip when PySAM is absent. The desktop test separately requires the
UI extra and offscreen Qt. The installation verifier resolves the declared
finance range separately in each fresh environment.
