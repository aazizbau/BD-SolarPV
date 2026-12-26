# Residential Cashloan fixture provenance

Step 1.6C reviews the inputs returned by `residential([100] * 25)` in
[the regression tests](../../tests/test_finance_regression.py). It covers
the parameter values shipped in the source distribution. Neither wheel
ships the tests. The external model and default files remain separate.

## Release identity and evidence

[PySAM's correspondence table](https://nrel-pysam.readthedocs.io/en/main/version_changes/8.0.0.html)
associates PySAM 8.0.0 with SAM 2026.7.3 and SSC 308. GitHub's commits
endpoint resolved both tags to the following commits during this review.

* [v8.0.0](https://github.com/NatLabRockies/pysam/tree/v8.0.0) →
  [4012cab007954dde906b7e8796ab0b329ddecec4](https://github.com/NatLabRockies/pysam/tree/4012cab007954dde906b7e8796ab0b329ddecec4)
* [2026.7.3.r0.ssc.308](https://github.com/NatLabRockies/SAM/tree/2026.7.3.r0.ssc.308) →
  [e6935c1cedd73196f7225bfc8b45870415ff6784](https://github.com/NatLabRockies/SAM/tree/e6935c1cedd73196f7225bfc8b45870415ff6784)

SHA-256 values cover raw file bytes, including line endings. The installed
preset was checked on Windows CPython 3.12 with NREL-PySAM 8.0.0.

| Evidence | SHA-256 |
| --- | --- |
| [PySAM LICENSE](https://github.com/NatLabRockies/pysam/blob/4012cab007954dde906b7e8796ab0b329ddecec4/LICENSE) | `d4b76bf2651a78c5073b1b20d87d79061412fdaeba9631cf40cebd3e2da95101` |
| [SAM LICENSE](https://github.com/NatLabRockies/SAM/blob/e6935c1cedd73196f7225bfc8b45870415ff6784/LICENSE) | `22b6f0585f60c136d6d3d196acf1cea2e69b9d84ac860125f9401960a7ef5a14` |
| [deploy/runtime/defaults/PVWatts_Residential.json](https://github.com/NatLabRockies/SAM/blob/e6935c1cedd73196f7225bfc8b45870415ff6784/deploy/runtime/defaults/PVWatts_Residential.json) | `342cf0f1684590a551e8f6197b558bba5a714d8a54acd65e2e6e8c64147f99ec` |
| [api/api_autogen/library/defaults/Cashloan_PVWattsResidential.json](https://github.com/NatLabRockies/SAM/blob/e6935c1cedd73196f7225bfc8b45870415ff6784/api/api_autogen/library/defaults/Cashloan_PVWattsResidential.json) | `efe542446eeef3b53e6b72c566e8be85ac33cb7f04e3c283582c753ef971ea2d` |
| Installed PySAM/defaults/cashloan_pvwattsresidential.df | `f95717ba4ac603e2f92965ac9e0762182f8b2b8550f490fb3168ae3b92525971` |

## Independent comparison

Count each named input once, including a complete array or matrix as one
field. The fixture has 147 unique names across 147 entries. Exclude Outputs,
normalize tuples to lists and compare numeric values directly with Python
equality (1 equals 1.0). No rounding, numeric tolerance, substitution of
missing fields or renaming was used for the raw comparisons.

| Reference compared with fixture | Equal | Different | Absent |
| --- | ---: | ---: | ---: |
| SAM runtime JSON | 136 | 1 | 10 |
| SAM generated Cashloan JSON | 143 | 3 | 1 |
| Raw PySAM 8.0.0 preset | 143 | 3 | 1 |
| Configured PySAM 8.0.0 preset | 147 | 0 | 0 |

The generated JSON's defaults and the raw preset matched on all 148 input
names and values. Both include `gen` and `annual_energy_value` outside the
fixture. The adapter supplies these once from hourly generation and the
annual reconciliation. The runtime file describes the larger scenario.
Absence there does not establish independent authorship.

* The only differing runtime field is `system_use_lifetime_output`. Both
  upstream representations use 1. The fixture uses 0 for a representative
  8,760-hour year instead of a lifetime generation vector.
* Four monthly inputs absent from the runtime file match the preset's
  single-cell zero matrices. They are `charge_w_sys_dc_tou_ym`,
  `charge_w_sys_fixed_ym`, `net_billing_credits_ym` and `nm_dollars_applied_ym`.
* Three more absent inputs match one-element zero vectors in the preset.
  They are `year1_hourly_dc_with_system`, `year1_hourly_e_fromgrid` and
  `year1_hourly_ec_with_system`. These placeholders are separate from generation.
* Both `utility_bill_wo_sys` and `utility_bill_w_sys` are absent in the
  runtime file and start as [0] in the preset. BD-SolarPV constructs
  year zero plus 25 operating years from signed benefits. In this case
  annual bills are 100 without PV and zero with PV.
* The tenth absent field, `true_up_credits_ym`, is also absent from the
  raw preset. BD-SolarPV supplies 26 rows of 12 zeros to exclude settlement.

To reproduce, save the two linked JSON files under their original names
outside the repository, verify their hashes and run the following from
the project root with the package and finance extra installed. Set
`directory` to the local download folder. The automated suite uses no downloads.

```python
import json
import runpy
from pathlib import Path
import PySAM.Cashloan as Cashloan

directory = Path("upstream")
fixture = runpy.run_path("tests/test_finance_regression.py")["residential"]([100] * 25)
preset = Cashloan.default("PVWattsResidential").export()
preset.pop("Outputs", None)

def flatten(groups):
    values = {k: v for group in groups.values() for k, v in group.items()}
    assert len(values) == sum(map(len, groups.values()))
    return json.loads(json.dumps(values))

def compare(reference):
    case = flatten(fixture)
    common = case.keys() & reference.keys()
    different = sorted(k for k in common if case[k] != reference[k])
    print(len(common) - len(different), different, sorted(case.keys() - reference.keys()))

def read(name):
    return json.loads((directory / name).read_text("utf8"))

compare(read("PVWatts_Residential.json"))
generated = flatten(read("Cashloan_PVWattsResidential.json")["defaults"])
assert generated == flatten(preset)
compare(generated)
compare(flatten(preset))
for key in ("gen", "annual_energy_value"):
    preset["SystemOutput"].pop(key)
preset["Lifetime"]["system_use_lifetime_output"] = 0
preset["ChargesByMonth"].update(
    true_up_credits_ym=[[0] * 12 for _ in range(26)],
    utility_bill_wo_sys=[0] + [100] * 25, utility_bill_w_sys=[0] * 26,
)
compare(flatten(preset))
```

## Redistribution assessment

Both pinned root licences grant BSD-3-Clause redistribution with or
without modification. The [SAM release README](https://github.com/NatLabRockies/SAM/blob/e6935c1cedd73196f7225bfc8b45870415ff6784/README.md)
identifies separate LGPL terms for Sandia stepwise and LHS libraries.
The fixture includes neither library. The pinned trees, relevant parent
directories, default files and project notices revealed no separate
licence or exception applying to these parameters. The direct match with
the generated API inputs supports treating them as upstream software
defaults under the two grants.

Retain the complete copyright notices, conditions and disclaimers in
source redistributions and reproduce them in accompanying documentation
or materials for binaries. Observe both non-endorsement clauses. Both
texts appear in [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).
BD-SolarPV claims no ownership of upstream defaults. They are outside
CC0. Original test logic, independently calculated references, synthetic
generation, benefit schedules and controlled overrides are distinguished
from upstream inputs. This review grants no blanket clearance for other
versions, full SAM datasets, solver binaries, third-party libraries or
future bundled applications. Repeat the comparison when changing defaults.
