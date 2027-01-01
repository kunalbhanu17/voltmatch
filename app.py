"""VoltMatch dashboard. Run: streamlit run app.py"""
import time
from dataclasses import replace
from pathlib import Path

import pandas as pd
import streamlit as st

from voltmatch.data import load_all
from voltmatch.matcher import decide
from voltmatch.model import LOAD_FACTOR, estimate_range

st.set_page_config(page_title="VoltMatch", page_icon="🔋", layout="wide")

if "batteries" not in st.session_state:
    (st.session_state.stations, st.session_state.drivers,
     st.session_state.batteries) = load_all()
    st.session_state.served = set()
stations = st.session_state.stations
drivers = st.session_state.drivers
batteries = st.session_state.batteries

st.title("🔋 VoltMatch by Team VoltMinds")
st.caption("The right battery for every driver. Simulated data, not real Battery Smart data.")
swap_tab, station_tab, results_tab = st.tabs(["Swap", "Station", "Results"])


def upcoming_for(driver):
    return [d for d in drivers if d.station == driver.station
            and d.id != driver.id and d.id not in st.session_state.served]


with swap_tab:
    left, right = st.columns([1, 2])
    with left:
        driver = st.selectbox("Driver", drivers,
                              format_func=lambda d: f"{d.name} ({d.id})")
        loads = list(LOAD_FACTOR)
        trip = st.number_input("Expected trip (km)", 5, 90, int(driver.trip_km),
                               key=f"trip_{driver.id}")
        load = st.selectbox("Load", loads, loads.index(driver.load),
                            key=f"load_{driver.id}")
        find = st.button("Find battery", type="primary", width="stretch")
    station = next(s for s in stations if s.id == driver.station)
    request = replace(driver, trip_km=float(trip), load=load)
    key = (driver.id, trip, load)
    if find:
        start = time.perf_counter()
        decision = decide(request, station, stations, batteries, upcoming_for(driver))
        st.session_state.result = (key, decision, (time.perf_counter() - start) * 1000)

    with right:
        saved = st.session_state.get("result")
        if st.session_state.get("message"):
            st.success(st.session_state.pop("message"))
        if saved and saved[0] == key:
            decision, ms = saved[1], saved[2]
            titles = {"give": "✅ Give battery", "wait": "⏳ Short wait, then battery",
                      "other_station": "📍 Go to another station: battery",
                      "mid_swap": "🔁 Plan a second swap. Start with battery",
                      "none": "⛔ No usable battery right now"}
            st.subheader(f"{titles[decision.action]} "
                         f"{decision.battery.id if decision.battery else ''}")
            st.write(decision.reason_en)
            st.write(decision.reason_hi)
            if decision.battery:
                b = decision.battery
                a, c, e, f = st.columns(4)
                a.metric("Range now", f"{decision.range_km:.0f} km")
                c.metric("Charge", f"{b.charge:.0%}")
                e.metric("Health", f"{b.health:.0%}")
                f.metric("Decided in", f"{ms:.1f} ms")
            if decision.action in ("give", "mid_swap") and st.button("Confirm swap"):
                decision.battery.station = "out"
                decision.battery.uses += 1
                st.session_state.served.add(driver.id)
                st.session_state.message = f"{decision.battery.id} given to {driver.name}."
                del st.session_state.result
                st.rerun()
        else:
            st.info(f"{station.name}: choose a driver, then click Find battery.")

with station_tab:
    chosen = st.selectbox("Station", stations, format_func=lambda s: s.name)
    here = [b for b in batteries if b.station == chosen.id]
    waiting = [d for d in drivers if d.station == chosen.id
               and d.id not in st.session_state.served]

    # Plan the longest trips first to see which batteries to keep for them.
    plan, free = {}, list(here)
    for d in sorted(waiting, key=lambda d: d.trip_km / LOAD_FACTOR[d.load], reverse=True):
        pick = decide(d, chosen, [chosen], free)
        if pick.action == "give":
            plan[pick.battery.id] = d
            free.remove(pick.battery)

    def status(b):
        if b.id in plan and plan[b.id].trip_km >= 40:
            return f"Saved for a long trip ({plan[b.id].name})"
        return "Ready" if b.charge >= 0.8 else "Charging"

    a, c = st.columns(2)
    a.metric("Batteries here", len(here))
    c.metric("Drivers expected", len(waiting))
    st.dataframe(pd.DataFrame([{
        "Battery": b.id, "Status": status(b), "Charge %": round(b.charge * 100),
        "Health %": round(b.health * 100), "Temp °C": b.temp_c,
        "Age (years)": b.age_years, "Uses this month": b.uses,
        "Range, medium load (km)": round(estimate_range(b, "medium")),
    } for b in here]), hide_index=True, width="stretch")

with results_tab:
    path = Path(__file__).parent / "results" / "summary.csv"
    if not path.exists():
        st.warning("Run `python -m voltmatch.simulation` first.")
    else:
        df = pd.read_csv(path)
        names = {"normal": "Normal day (20 drivers)", "busy": "Overloaded (32 drivers)"}
        scenario = st.radio("Scenario", list(names), format_func=names.get, horizontal=True)
        part = df[df.scenario == scenario].set_index("rule")
        st.caption("30 simulated days, 50 batteries, average of 10 runs.")
        charts = [("stranded", "Drivers stranded"), ("trips_ok", "Trips finished without trouble"),
                  ("wait_min", "Waiting time (minutes)"),
                  ("health_lost_pct", "Average battery health lost (points)")]
        cols = st.columns(2)
        for i, (column, title) in enumerate(charts):
            with cols[i % 2]:
                st.markdown(f"**{title}**")
                st.bar_chart(part[column], horizontal=True, height=180,
                             x_label="", y_label="")
        st.dataframe(part.drop(columns="scenario"), width="stretch")
