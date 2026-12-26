# Eight-week course

The ten notebooks and original Streamlit app require the GitHub checkout.
These links point to the reviewed course at commit `71511d0`. The source
archive includes this index. Both packages install the educational
`bdsolarpv` modules. From the checkout root in an active virtual environment
run `python -m pip install ".[course]"`, then `python -m jupyterlab` or
`python -m streamlit run app/Home.py`. The exercises describe learning goals.
See the [application guide](../README.md) for implemented functionality.

- [week01_solar_geometry.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week01_solar_geometry.ipynb) - Compare noon elevation in Dhaka across seasons.
- [week02_weather_data.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week02_weather_data.ipynb) - Check hourly coverage before exporting three years of weather to Parquet.
- [week03_pv_physics.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week03_pv_physics.ipynb) - Compare module efficiencies from three datasheets.
- [week04_pv_simulation.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week04_pv_simulation.ipynb) - Compare a rough energy estimate with annual ModelChain output.
- [week05_battery_grid.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week05_battery_grid.ipynb) - Compare hourly grid flows before and after storage.
- [week06_rooftop_gis.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week06_rooftop_gis.ipynb) - Compare the area estimate with module placement on projected building footprints.
- [week07_optimization.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week07_optimization.ipynb) - Vary project costs and compare discounted cash flows over 25 years.
- [week08_validation.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week08_validation.ipynb) - Compare monthly simulated and measured generation, then document uncertainty.
- [week01_lesson01_solar_physics.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week01_lesson01_solar_physics.ipynb) - Compare photon energies with the silicon bandgap.
- [week01_lesson02_solar_geometry.ipynb](https://github.com/aazizbau/BD-SolarPV/blob/71511d0f7ff58d148e98f74cc052ff7661852265/notebooks/week01_lesson02_solar_geometry.ipynb) - Plot geometric and apparent elevation in Dhaka.
