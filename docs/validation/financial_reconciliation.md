# Annual financial reconciliation

The [finance module](../../src/bdsolar/finance.py) reconciles the annual
value of electricity used by the Cashloan adapter. The ledger runs without
PySAM. It implements generic accounting, with no Bangladesh tariff or
net-metering rules. It does not derive annual values from the two-hour
Dhaka example or connect the illustrative BDT bill to the financial model.

## Accounting contract

For each operating year t, let W be the bill without PV, P the bill with
PV and C a separate settlement **excluded from both bills**. Use the same
monetary unit, scale and period throughout. Positive bills are expenses,
negative bills are net credits, positive C adds value and negative C
deducts value. Benefits may be negative.

```text
bill_savings[t]             = W[t] − P[t]
calculated_total_benefit[t] = bill_savings[t] + C[t]
reconciliation_difference  = supplied_annual_benefit[t] − calculated_total_benefit[t]
```

Omit the settlement vector only when there is no separate stream. If a
credit has already lowered the bill, enter no separate credit for it.
An aggregate bill cannot reveal its components. The caller must determine
which credits are embedded using the source bills and settlement records.

| Case | Without PV | With PV | Separate | Savings | Calculated | Supplied | Outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| A ordinary | 120000 | 40000 | 0 | 80000 | 80000 | 80000 | Reconciled |
| B separate credit | 120000 | 40000 | 10000 | 80000 | 90000 | 90000 | Reconciled |
| C credit in bill | 120000 | 30000 | 0 | 90000 | 90000 | 90000 | Reconciled |
| D unexplained | 120000 | 40000 | 10000 | 80000 | 90000 | 100000 | Reject difference +10000 |
| E increased cost | 50000 | 60000 | 0 | −10000 | −10000 | −10000 | Reconciled |

## Core API

```python
from bdsolar.finance import reconcile_annual_benefits

ledger = reconcile_annual_benefits(
    [120000, 50000], [40000, 60000],
    analysis_period=2,
    separate_settlement_credit=[10000, 0],
    supplied_annual_benefit=[90000, -10000],
)
assert [row.calculated_total_benefit for row in ledger] == [90000, -10000]
```

Each immutable record has a one-based `operating_year` and fields
`bill_without_pv`, `bill_with_pv`, `bill_savings`, `separate_settlement_credit`,
`calculated_total_benefit`, `supplied_annual_benefit`,
`reconciliation_difference` and `status`. Monetary fields share the caller's
unit. Omitting the optional supplied vector yields status `calculated` with
the supplied amount and difference both None. A matching vector yields
`reconciled`. A mismatch raises ValueError with the operating year,
supplied amount, calculated amount and signed difference. Differences in
different years cannot offset each other.

## Cashloan interface and timing

The original three positional arguments are retained. The third argument
is the full annual benefit **including** any separate settlement. The
keyword-only credit explains that total. The adapter validates the total
and sends the calculated amount once through `annual_energy_value`.

```python
from bdsolar.finance import cashloan

def evaluate(inputs, hourly_ac_kw, annual_totals, external_credits):
    # inputs must contain the complete, consistently configured Cashloan model.
    return cashloan(inputs, hourly_ac_kw, annual_totals,
                    separate_settlement_credit=external_credits)
```

- The analysis period N is an integer from 1 to 100, requiring an operating
  year and respecting the PySAM 8 upper bound. A preset's integral 25.0 is valid.
- Both ledger bills, the optional credit vector and supplied totals use N
  operating entries. The adapter requires supplied totals. Cashloan's native
  `ChargesByMonth.utility_bill_wo_sys` and `utility_bill_w_sys` each require
  N+1 entries with a literal zero in year zero. The adapter strips those
  placeholders for reconciliation and prepends zero to the model value vector.
- Missing or partial native bill pairs are rejected. Raw PySAM 8.0.0
  required both arrays and rejected a single zero placeholder for a 25-year
  project. A missing bill cannot be inferred from an annual benefit.
  Existing matched calls without separate settlements continue to work.
- The adapter retains 8,760 representative hourly AC kW values. It passes
  copies of validated bill and credit arrays to the native model and returns
  its original raw output dictionary. PySAM labels annual monetary amounts
  in dollars. The caller supplies native-scale amounts. No conversion occurs.

## Native credit channels

In the [residential fixture](financial_regression.md), raw PySAM 8.0.0 was
probed with 100 in the last month of every operating year in one field at
a time, with both annual bills zero.

| Native field | Meaning in the installed descriptors |
|---|---|
| `true_up_credits_ym` | Net annual true-up payments |
| `net_billing_credits_ym` | Net billing credit |
| `nm_dollars_applied_ym` | Applied net metering credit |

For each field, the change from the no-credit case at fixed annual energy
value was zero in NPV and the reported energy-value array. Changing the
annual energy value from 0 to 100 raised NPV by 977.5018635061715.
These observations are fixture-specific. The three fields have distinct
meanings and the adapter never sums them into an extra benefit.

The adapter accepts finite (N+1) × 12 matrices with zero year-zero rows.
The two inactive billing and net-metering matrices can also use the
preset's single zero cell. The true-up matrix must be complete. With
no separate settlement, native credits must already be accounted for in
the bills. If any separate settlement is nonzero, nonzero entries in any
of these native channels are rejected across the model. Even when two
credits might be distinct, the supplied arrays cannot prove separation.
Explicit duplicate generation and energy-value fields remain prohibited.

## Precision and acceptance evidence

The absolute reconciliation tolerance is 1e−7 monetary units with no
relative allowance. This accommodates binary64 noise at the worked
examples' precision and stays far below a 0.01-unit discrepancy. Round
bills and benefits on the same basis before calling. At extreme scales
binary64 cannot distinguish all small differences. Inputs must be finite
real numbers. Boolean values, missing entries, nonnumeric values,
nonfinite subtraction or addition and overflowing annual-series sums
raise ValueError. Series sums use compensated high-precision summation
via `math.fsum`.

With zero bill differences and all other residential assumptions fixed,
base NPV was −21187.786244045474. A 50-digit Decimal calculation discounts
each settlement at the end of year t by dividing by
`(1.064 × 1.025)^t`. The nominal rate is 9.06%. Only the observed
increment uses subtraction of model NPVs.

| Settlement | Independent ΔNPV | PySAM ΔNPV | Absolute error |
|---|---:|---:|---:|
| 100 in years 1–25 | 977.5018635061669 | 977.5018635061715 | 4.6495e−12 |
| 100 in year 1 | 91.69264624977077 | 91.69264624977222 | 1.4557e−12 |
| 100 in year 25 | 11.43833116634128 | 11.43833116634778 | 6.4967e−12 |

The existing NPV tolerances remain 1e−8 absolute and 1e−12 relative.
The 26 energy-value entries must match exactly, including year zero.
The tests repeat the calls and inspect the original inputs for mutation.
These checks establish single application of this stream under the fixture.
See [financial units](financial_units.md) for subsequent FIN-002 checks.

At commit `096802514794c846b8380eefbd8e2b656cf12cba`,
[Step 1.5.3A CI](https://github.com/aazizbau/BD-SolarPV/actions/runs/51562692133)
passed all 17 jobs and 34 independent installations. Expanded jobs passed
547 tests each. Core jobs passed 511 with 36 expected skips each. All
three settlement sensitivities agreed with analytical values within 6.5e-12.

## Reproduce

On Windows CPython 3.12.16 with PySAM 8.0.0, all 95 new tests and
547 tests overall passed. The minimum-core environment passed 511 tests
with 36 expected skips and one pandas PyArrow deprecation warning.
Both finance artifact installations passed independently.

From a development environment with the finance extra installed, run

```sh
python -m pytest -q -rs tests/test_finance_reconciliation.py tests/test_finance_regression.py
python -m pytest -q -rs tests/test_energy_balance.py tests/test_billing.py tests/test_optional.py
python -m pytest -q -rs
python -m build
python scripts/verify_install.py --profile finance
```

Core environments run ledger and pre-execution validation tests without
PySAM. The installed finance probe checks the original representative-year
fixture. The settlement sensitivity cases run in the finance-enabled tests.
