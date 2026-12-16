# BD-SolarPV

A Python course project for exploring rooftop solar potential in Bangladesh.
Start with [solar physics](notebooks/week01_lesson01_solar_physics.ipynb)
and [solar geometry](notebooks/week01_lesson02_solar_geometry.ipynb).
The [course guide](docs/course.md) links all eight weekly starter notebooks.

## Setup

Use Python 3.12 for the course. If this workspace already has a prepared
`.course-env`, use these PowerShell commands. Its Python runtime lives under
`.venv/runtimes`, so keep both directories together.

```powershell
.\.course-env\Scripts\python.exe -m pytest -q
.\.course-env\Scripts\python.exe -m streamlit run app/Home.py
.\.course-env\Scripts\python.exe -m jupyterlab
```

### Fresh checkout

From the project root in Windows PowerShell, create
a virtual environment if you do not already have one, then install the package.

```powershell
# Skip this first command when reusing .venv
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m jupyterlab
```

On Linux or WSL, use a separate environment inside the Linux filesystem.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m jupyterlab
```

For the solar elevation dashboard, run `python -m streamlit run app/Home.py`
using the environment's Python. Change the site in [simulation.yaml](configs/simulation.yaml).
The array settings are examples for later lessons.

The editable install makes `bdsolarpv` available to the notebooks.
Use `python -m pip install -r requirements-full.txt` for the later weeks,
or install just one group, for example `python -m pip install -e ".[gis]"`.
Dependency groups are defined in [pyproject.toml](pyproject.toml). To reproduce the tested Windows Python 3.12 package versions, add
`-c constraints-win-py312.txt` to the Week 1 install command. Check binary package availability for your Python and platform.

## Project layout

- `src/bdsolarpv/` contains working physics and geometry functions. The other modules reserve space for future lessons.
- `app/` contains the Streamlit entry point and a directory for additional pages.
- `configs/` holds site defaults and an empty Bangladesh tariff template. Record the utility, source and effective date before using any rates.
- `data/` holds local inputs. Follow the [data inventory](data/README.md) for provenance.
- `outputs/` holds generated figures and tables. Git ignores datasets and outputs.
- `tests/` checks reference values, input validation and solar position.

## Model assumptions

The analytical model uses a 365-day Cooper approximation, decimal solar hours,
a flat horizon and UTC+6 by default. Angles are degrees clockwise from north
for azimuth, with undefined azimuth at zenith. Use timezone-aware timestamps
with the pvlib SPA wrapper for date-specific calculations. The dashboard
samples every five minutes. Irradiation uses trapezoidal integration of
instantaneous W/m^2 samples against elapsed hours.

These educational calculations do not establish roof suitability, actual generation
or regulatory eligibility. Weather, storage, GIS and economic models remain course work.
