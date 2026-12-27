# Energy balance and illustrative billing

Step 1.5.1 covers FIN-003 and the energy and illustrative billing portion
of TEST-002. The model compares consumption and AC generation at the
same meter over the same intervals. Each row already contains energy in
kWh. Duration was applied when converting AC power to energy. Applying
it again would undercount short intervals.

[Step 1.5.1 run 51325196607](https://github.com/aazizbau/BD-SolarPV/actions/runs/51325196607)
at `fbb4dfa29d3830ea2d702826c91629131ca8ff14` passed 17 jobs and
34 independent installations with identical Dhaka summaries. Expanded
jobs passed 422 tests each. Core jobs passed 419 with three expected skips.
The [Cashloan regression](financial_regression.md) uses separate synthetic inputs.

## Interval and period identities

For generation G and consumption L, both finite and nonnegative, define

- Self-consumption U = min(G, L)
- Import I = max(L − G, 0)
- Export X = max(G − L, 0)

Each row satisfies G = U + X and L = U + I. Self-consumption lies between
zero and both inputs. At least one of I and X is zero for each row. Both
can be positive in the period totals. Sum each flow separately to preserve
both identities. Netting total generation against total demand first would
implicitly move energy across time.

## Flat prices

Let b be the import price and s the export price in BDT/kWh. Both must be
finite and nonnegative. All amounts below are in BDT.

- Before PV = b × ΣL
- After PV = b × ΣI − s × ΣX
- Savings = Before PV − After PV = b × ΣU + s × ΣX

The last equality follows by substituting ΣL = ΣU + ΣI. The implementation
uses the last expression to retain small savings when the bills are nearly
equal. There is no interval or currency rounding step.

| Interval | G (kWh) | L (kWh) | U (kWh) | I (kWh) | X (kWh) |
|---|---:|---:|---:|---:|---:|
| 1 | 0 | 3 | 0 | 3 | 0 |
| 2 | 5 | 1 | 1 | 0 | 4 |
| 3 | 2 | 2 | 2 | 0 | 0 |
| Total | 7 | 6 | 3 | 3 | 4 |

At b = 10 and s = 3, the original bill is 6 × 10 = 60. The new bill
is 3 × 10 − 4 × 3 = 18. Savings are 42. With both prices at 5, the
same flows give 30 before, −5 after and 35 saved. The model allows
unlimited illustrative credits. A negative result does not establish
a right to payment.

With load and no rates the energy flows are available and billing is
unavailable. Without load or rates only generation is assessed. Rates
without load, incomplete rate pairs and invalid observations are errors.
Missing consumption is never assumed to be zero.

## Numerical checks

Energy arithmetic uses binary64 values. Summation with `math.fsum`
avoids fixed-width integer accumulation. Two loads of 2^62 sum to 2^63
and two of 2^63 sum to 2^64. Large integer CSV fields can use floating
representation beyond the unsigned integer range. Binary64 cannot
distinguish all neighbouring integers above 2^53. A 1 kWh saving on
a 1e308 kWh load at b = 1 can therefore remain visible in savings even
when the two displayed bill values round to the same number.

An aggregate of two 1e308 kWh loads exceeds the finite range. A single
1e308 kWh load at b = 10 also exceeds it when priced. The application
checks energy inputs, derived flows, totals, charges, credits, net bill and
savings. An unrepresentable required result raises ValueError. The CLI
returns exit code 2 with an `invalid_input` JSON error on stderr. Simulation
validation precedes export. Export serializes both JSON documents before
writing any file, protecting existing results on JSON validation failure.
This does not guarantee atomic writes during a filesystem failure.

The energy tests use scalar min/max identities and seed 151. The billing
tests use hand calculations and exact decimal interval costs with seed
2026151. Energy and hand-worked price comparisons allow 1e−12 relative
or 1e−12 absolute error in their respective units. Random monetary checks
use 1e−12 relative or 1e−9 BDT absolute to allow binary conversion and
summation near zero. Power-of-two totals are checked exactly. The existing
Dhaka and physical regression tolerances are unchanged.

## Reproduction

Run from the checkout in an installed development environment.

```sh
python -m pytest -q tests/test_energy_balance.py tests/test_billing.py
python -m pytest -q tests/test_pv_physics.py tests/test_irradiance_quality.py
python -m pytest -q -rs
python -c "from bdsolar import simulate; print(simulate('examples/dhaka.json', offline=True).summary)"
bdsolar run examples/dhaka.json --offline --out outputs/dhaka-billing
python -m build
python scripts/verify_install.py --profile core --constraints constraints/min-core-py312.txt
```

## Export checks for the current dispatch model

For each row use the timestamp-derived duration in hours, including
fractional hours. Let G be AC generation, L demand, S self-consumption,
I grid imports and E grid exports, all in kWh.

```text
G = ac_w * hours / 1000
G = S + E
L = S + I
S = min(G, L)
I = max(L - G, 0)
E = max(G - L, 0)
```

The first two balances alone allow equal increases in both exchanges
with a compensating decrease in self-consumption. The last three rules
exclude that case because the current model serves local load first
without storage. A future battery or other dispatch policy needs separate
equations. Without load observations, check generation and yield only.
The [export verification guide](safe_exports.md) documents exact zero
handling, floating-point tolerances and the limits of these checks.

Run `python -m pytest -q tests/test_export_scientific_consistency.py`
to exercise staged and independently rehashed results.

## Interpretation

Interval averaging can conceal imports and exports within a row. There
is no battery, demand charge, time-of-use pricing, tax, settlement period
or credit rollover here. This comparison does not implement verified
Bangladesh tariff or net-metering regulations. It does not validate measured
rooftop performance or the separate PySAM financial adapter.
