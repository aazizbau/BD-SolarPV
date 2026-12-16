from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

from bdsolarpv.solar_geometry import get_solar_position

config = Path(__file__).resolve().parents[1] / "configs" / "simulation.yaml"
site = yaml.safe_load(config.read_text(encoding="utf8"))["site"]
st.title("BD-SolarPV")
st.subheader(f"Solar elevation in {site['name']}")
day = st.date_input("Local date")
times = pd.date_range(str(day), periods=288, freq="5min", tz=site["tz"])
frame = get_solar_position(times, site["latitude"], site["longitude"], site["altitude"])
st.metric("Peak sampled elevation", f"{frame.elevation.max():.2f} degrees")
st.caption(f"Geometric elevation in degrees by local hour ({site['tz']}).")
frame.index = frame.index.tz_localize(None)
st.line_chart(frame["elevation"])
