# PV physics regression checks

TEST-001 checks mathematical consistency of the interval engine at commit
3e82a8f. The reference results below use scalar arithmetic. The measured
software outputs come from a local run with pvlib 0.16.1.

## Numerical sizing limits

The array rating in watts is `capacity_kwp * 1000`. The DC/AC ratio is
array DC nameplate power divided by inverter AC nameplate power. Divide
the array rating by `dc_ac_ratio` to obtain the AC rating, then divide
that result by nominal efficiency (0.96) to obtain the PVWatts inverter
DC input limit. The last division can overflow even for a finite AC rating.

Scenario loading and production require both inputs and each rating to
remain finite and strictly positive in binary64. A positive subnormal
rating is allowed. Conversion overflow and rounding to zero are errors.
Calculations use local values and keep the original inputs in provenance.
Production checks DC before clipping and after losses, traps invalid
inverter arithmetic, and checks AC power and interval energy. Legitimate
zero output remains possible, including at night and with total losses.

Unsupported sizing raises `ValueError` before simulation output is written.
The CLI returns exit code 2 and an `invalid_input` JSON diagnostic on stderr.
These checks establish numerical representability only. They impose no
equipment size ceiling and cannot establish safe or practical sizing,
equipment compatibility or field accuracy.

## Derivation

Angles are in degrees, converted to radians for trigonometry. Let z be
apparent zenith, A solar azimuth, b surface tilt from horizontal and F
surface azimuth. Both azimuths increase clockwise from north. Irradiances
are in W/m². GHI and DHI are horizontal global and diffuse irradiance.
DNI is direct normal irradiance.

1. The sun and panel normal have vertical components cos z and cos b.
   Their horizontal projections have lengths sin z and sin b and differ
   by A − F. Their dot product gives
   `c = cos z cos b + sin z sin b cos(A − F)`. Only the front receives
   beam, so `B = DNI max(0,c)`.
2. For an isotropic hemisphere the projected [sky fraction](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.irradiance.isotropic.html)
   is `f = (1 + cos b)/2`. Its complement views the
   [ground](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.irradiance.get_ground_diffuse.html).
   Sky diffuse is `S = DHI f` and ground reflection is
   `R = 0.2 GHI (1 − f)` for albedo 0.2. Daytime plane-of-array
   irradiance is `H = B + S + R`. At midpoint z ≥ 90° the engine sets H
   to zero. A change in endpoint daylight status flags a crossing without
   splitting the interval.
3. In the [Faiman model](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.temperature.faiman.html),
   heat dissipation per kelvin is `25 + 6.84 v` in W/(m² K) for wind
   speed v in m/s. Dividing H by this coefficient gives the rise above
   ambient air temperature, `T = T_air + H/(25 + 6.84 v)` in °C.
   The engine uses this estimated module temperature as a cell temperature
   proxy. No cell temperature was measured.
4. Normalizing H to 1000 W/m² and applying the linear temperature
   coefficient −0.004/K gives [PVWatts DC](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.pvsystem.pvwatts_dc.html)
   gross power `G = P_stc (H/1000) [1 − 0.004 (T − 25)]` in W.
   P_stc is installed kWp times 1000. Net DC is
   `P = max(0,G) (1 − loss_fraction)`.
5. For DC/AC ratio r the AC ceiling is `C = P_stc/r` W. At nominal
   efficiency 0.96 the corresponding DC input is `L = C/0.96`.
   With `x = P/L > 0`, the [PVWatts inverter](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.inverter.pvwatts.html)
   has `η = (0.96/0.9637) (0.9858 − 0.0162x − 0.0059/x)`.
   At x = 1 the parenthesis equals 0.9637, hence η = 0.96.
   `AC = max(0,min(C,ηP))` W. At P = 0 return zero directly.
6. Constant interval power gives `E = AC × minutes / 60000` kWh
   from 60 minutes per hour and 1000 W per kW. Sum interval energies
   for unequal durations.

## Independent benchmarks

Each 30-minute case uses 1 kWp, z = 60°, A = 180°, GHI = 500,
DNI = 800, DHI = 100, air at 25 °C, zero wind, 10% loss and r = 1.2.
Horizontal closure gives 800 × 0.5 + 100 = 500. Substitution gives
the following geometric factors and simplifies the thermal and DC steps
to `T = 25 + H/25`, `G = H (1 − 0.00016 H)`, `P = 0.9 G`.
For the inverter use `x = 0.001152 P` and divide AC by 2000 for energy.

| Case | Tilt | Facing | c | f |
|---|---:|---:|---:|---:|
| A horizontal | 0° | 180° | 0.5 | 1 |
| B normal incidence | 60° | 180° | 1 | 0.75 |
| C sun behind panel | 60° | 0° | −0.5 | 0.75 |

Absolute error is |actual − expected|. Relative error divides that
difference by the absolute reference value and is undefined at zero.
Errors are rounded to four significant figures.

| Case | Quantity | Expected | Actual | Absolute error | Relative error |
|---|---|---:|---:|---:|---:|
| A | Beam W/m² | 400 | 400.0000000000001 | 1.137e-13 | 2.842e-16 |
| A | Sky W/m² | 100 | 100 | 0 | 0 |
| A | Ground W/m² | 0 | 0 | 0 | — |
| A | POA W/m² | 500 | 500.0000000000001 | 1.137e-13 | 2.274e-16 |
| A | Temperature °C | 45 | 45 | 0 | 0 |
| A | Gross DC W | 460 | 460.0000000000001 | 1.137e-13 | 2.471e-16 |
| A | Net DC W | 414 | 414.0000000000001 | 1.137e-13 | 2.746e-16 |
| A | AC W | 398.26602786276777 | 398.26602786276794 | 1.705e-13 | 4.282e-16 |
| A | Energy kWh | 0.19913301393138388 | 0.19913301393138397 | 8.327e-17 | 4.181e-16 |
| B | Beam W/m² | 800 | 800 | 0 | 0 |
| B | Sky W/m² | 75 | 75 | 0 | 0 |
| B | Ground W/m² | 25 | 24.999999999999993 | 7.105e-15 | 2.842e-16 |
| B | POA W/m² | 900 | 900 | 0 | 0 |
| B | Temperature °C | 61 | 61 | 0 | 0 |
| B | Gross DC W | 770.4 | 770.4 | 0 | 0 |
| B | Net DC W | 693.36 | 693.36 | 0 | 0 |
| B | AC W | 666.8506933608761 | 666.8506933608761 | 0 | 0 |
| B | Energy kWh | 0.33342534668043805 | 0.33342534668043805 | 0 | 0 |
| C | Beam W/m² | 0 | 0 | 0 | — |
| C | Sky W/m² | 75 | 75 | 0 | 0 |
| C | Ground W/m² | 25 | 24.999999999999993 | 7.105e-15 | 2.842e-16 |
| C | POA W/m² | 100 | 100 | 0 | 0 |
| C | Temperature °C | 29 | 29 | 0 | 0 |
| C | Gross DC W | 98.4 | 98.4 | 0 | 0 |
| C | Net DC W | 88.56 | 88.56 | 0 | 0 |
| C | AC W | 81.71959244872014 | 81.71959244872014 | 0 | 0 |
| C | Energy kWh | 0.04085979622436007 | 0.04085979622436007 | 0 | 0 |

## Acceptance and coverage

The allowed error is the larger of 1e−12 times the absolute reference
and the absolute tolerance of 1e−6 W/m², 1e−6 °C, 1e−6 W or 1e−9 kWh.
Zero references use the absolute tolerance alone. The rated efficiency
check uses 1e−12 absolute. All three benchmarks passed.

The tests supply solar angles by timestamp for both boundaries and
midpoints. Wrappers record arguments and return values of the original
transposition, Faiman and DC functions. Final POA, net DC, AC and energy
come directly from the interval table. Each run checks finite physical
outputs, nonnegative electrical output, the AC ceiling and unchanged
weather data. QC ratios may be undefined at zero irradiance.

At 1000 W/m² and zero wind, setting ambient to target minus 40 °C
prescribes the DC temperature without bypassing Faiman. The 1 kWp
slope is −4 W/K. Wind cools the module at fixed positive irradiance
and fixed ambient temperature. DC scales with capacity at fixed weather,
orientation and fractional loss. Clipping can break AC proportionality.
A 2 kWp array with ratio 2 holds AC at 1000 W for 1, 5, 15, 30 and
60 minutes, yielding 111/60 = 1.85 kWh.

In separate in-memory copies of production, reversing the coefficient
failed `test_dc_temperature_slope`. Omitting or squaring the retained
fraction failed `test_single_loss[0.1]`. Dividing watt-hours by 100
failed `test_clipped_energy`. Using the AC ceiling as the DC limit
failed `test_inverter[2]`. No altered engine is shipped.

These synthetic checks establish implementation consistency only.
They cannot establish accuracy against Bangladesh rooftop measurements.
They isolate solar geometry, omit local shading and assume uniform
conditions within each interval. The Dhaka example checks continuity
with earlier software results.

## Reproduce offline

Run from the repository root with the project and test dependencies installed.

```sh
python -m pytest -q tests/test_pv_physics.py
python -m pytest -q tests/test_irradiance_quality.py -k dhaka_modes
python -c "from bdsolar import simulate; print(simulate('examples/dhaka.json').summary)"
python -m pytest -q -rs
```
