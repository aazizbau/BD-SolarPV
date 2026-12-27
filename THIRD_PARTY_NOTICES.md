# Third-party notices

## Distribution context

BD-SolarPV declares separately installed Python dependencies. Neither
distribution contains their installation trees or native binaries. The
source archive contains a test fixture with upstream-derived parameter
values. No other vendored library was identified. Upstream terms apply
independently to their respective materials.

Core packages are required. The named feature and course groups are
optional. The all group combines ui, finance, geo and weather. The gis
group also selects geo. Development and build tools serve separate roles.
These links identify versioned release metadata from the source inventory.
Labels describe the inspected releases and may omit embedded component terms.
PySide6-Essentials and Streamlit labels describe package metadata.
They do not clear every plugin, browser asset or font. Release references
are inspection samples, not dependency pins. Earlier local samples were
[pvlib 0.16.1](https://pypi.org/pypi/pvlib/0.16.1/json) and
[pyarrow 26.0.1](https://pypi.org/pypi/pyarrow/26.0.1/json).

| Project and release | Groups | Reported terms |
| --- | --- | --- |
| [numpy 2.5.5](https://pypi.org/pypi/numpy/2.5.5/json) | core | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| [scipy 1.18.1](https://pypi.org/pypi/scipy/1.18.1/json) | core | BSD-3-Clause |
| [pandas 3.1.2](https://pypi.org/pypi/pandas/3.1.2/json) | core | BSD-3-Clause |
| [pvlib 0.16.2](https://pypi.org/pypi/pvlib/0.16.2/json) | core | BSD-3-Clause |
| [tzdata 2026.6](https://pypi.org/pypi/tzdata/2026.6/json) | core | Apache-2.0 |
| [PyYAML 6.0.5](https://pypi.org/pypi/PyYAML/6.0.5/json) | core | MIT |
| [jsonschema 4.26.0](https://pypi.org/pypi/jsonschema/4.26.0/json) | core | MIT |
| [PySide6-Essentials 6.12.1](https://pypi.org/pypi/PySide6-Essentials/6.12.1/json) | ui | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| [NREL-PySAM 8.0.0](https://pypi.org/pypi/NREL-PySAM/8.0.0/json) | finance, storage | BSD-3-Clause |
| [shapely 2.2.0](https://pypi.org/pypi/shapely/2.2.0/json) | geo | BSD-3-Clause |
| [geopandas 1.2.1](https://pypi.org/pypi/geopandas/1.2.1/json) | geo | BSD-3-Clause |
| [rasterio 1.5.2](https://pypi.org/pypi/rasterio/1.5.2/json) | geo | BSD-3-Clause |
| [pyproj 3.8.0](https://pypi.org/pypi/pyproj/3.8.0/json) | geo | MIT |
| [requests 2.34.2](https://pypi.org/pypi/requests/2.34.2/json) | weather | Apache-2.0 |
| [xarray 2026.12.0](https://pypi.org/pypi/xarray/2026.12.0/json) | weather | Apache-2.0 |
| [pyarrow 27.0.0](https://pypi.org/pypi/pyarrow/27.0.0/json) | weather | Apache-2.0 |
| [matplotlib 3.11.2](https://pypi.org/pypi/matplotlib/3.11.2/json) | course | Matplotlib licence (custom) |
| [jupyterlab 4.7.0](https://pypi.org/pypi/jupyterlab/4.7.0/json) | course | BSD-3-Clause |
| [pytest 9.2.0](https://pypi.org/pypi/pytest/9.2.0/json) | course, dev | MIT |
| [streamlit 1.68.0](https://pypi.org/pypi/streamlit/1.68.0/json) | course | Apache-2.0 |
| [plotly 7.2.0](https://pypi.org/pypi/plotly/7.2.0/json) | course | MIT |
| [folium 1.0.0](https://pypi.org/pypi/folium/1.0.0/json) | gis | MIT |
| [leafmap 0.64.8](https://pypi.org/pypi/leafmap/0.64.8/json) | gis | MIT |
| [numpy-financial 1.1.0](https://pypi.org/pypi/numpy-financial/1.1.0/json) | analysis | BSD-3-Clause |
| [SALib 1.6.0](https://pypi.org/pypi/SALib/1.6.0/json) | analysis | MIT |
| [pydantic 2.14.4](https://pypi.org/pypi/pydantic/2.14.4/json) | analysis | MIT |
| [reportlab 5.2.0](https://pypi.org/pypi/reportlab/5.2.0/json) | analysis | BSD-3-Clause |
| [build 1.6.1](https://pypi.org/pypi/build/1.6.1/json) | dev | MIT |
| [wheel 0.48.0](https://pypi.org/pypi/wheel/0.48.0/json) | dev | MIT |
| [setuptools 84.2.1](https://pypi.org/pypi/setuptools/84.2.1/json) | dev, build-system | MIT |

## Native and downstream distribution

Check Qt modules, Shiboken, plugins and replacement rights against
[Qt guidance](https://www.qt.io/development/open-source-lgpl-obligations).
Review SSC, SAM API, solvers, GDAL, PROJ grids, GEOS, Arrow, codecs,
OpenBLAS, runtime DLLs, fonts and browser assets for the actual target.
Future standalone installers, Linux bundles and containers require their
own inventory, applicable notices and source delivery review.
For Qt for Python, review the [module licences](https://doc.qt.io/qtforpython-6/licenses.html)
and the selected commercial or open-source route. Preserve applicable
Arrow NOTICE material and check compression components individually.
Keep pvlib database, example and irradiance resource rights separate
from software terms. No permission for rebundling follows from this table.

## Reference methods and examples

The README credits Long and Dutton for BSRN comparison criteria adapted
to interval data. The course uses pvlib APIs and scientific equations.
No separate upstream implementation was identified in that review.
Retain source credits and verify any third-party extracts individually.

The source tests in tests/test_finance_regression.py encode a residential
case matching PySAM 8.0.0 PVWattsResidential inputs with controlled overrides.
Other finance tests reuse that fixture. The optional smoke test and install
probe load upstream defaults at runtime. These parameters are excluded
from project CC0. The parameter selection derives from
[PySAM 8.0.0](https://github.com/NatLabRockies/pysam/blob/4012cab007954dde906b7e8796ab0b329ddecec4/LICENSE)
and [SAM 2026.7.3](https://github.com/NatLabRockies/SAM/blob/e6935c1cedd73196f7225bfc8b45870415ff6784/LICENSE).
Retain both BSD-3-Clause notices below. BD-SolarPV supplies its own test
logic, synthetic generation and payment schedules, and analytical references.
See docs/licensing/pysam_fixture_provenance.md in the source distribution.

## NREL-PySAM 8.0.0 distribution notice

```text
BSD 3-Clause License

Copyright (c) 2019, 2022 Alliance for Energy Innovation, LLC
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## SAM 2026.7.3, SSC 308 distribution notice

```text
BSD 3-Clause License

Copyright (c) 2017, 2022 Alliance for Energy Innovation, LLC
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```
