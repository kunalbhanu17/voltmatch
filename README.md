# VoltMatch

**Smart battery-to-driver matching for EV swap stations**

HackSmart 2.0 | Team VoltMinds | Problem statement: Right Battery, Right Driver

> **Status: first working version.** All batteries, drivers and results here are simulated. No real Battery Smart data is used.

## The problem

Batteries at a swap station differ in charge, age and health. Drivers differ in distance and load. A weak battery can leave a driver stranded, while giving the strongest battery to a short trip wastes it.

## What VoltMatch does

1. **Estimates range** from charge, health, temperature and load.
2. **Rejects unsafe batteries.** Every trip needs 15% spare range, plus 1% for each year of battery age.
3. **Looks ahead.** It prefers choices that leave enough range for the drivers expected next.
4. **Picks the best fit**, wasting little range, sharing use between batteries and avoiding weak batteries on heavy loads.
5. **Explains the choice** in English and Hindi.
6. **Has a backup plan**: a wait of up to 15 minutes, another station within 5 km, or a planned second swap.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

Other commands:

```
python -m voltmatch.data         # make the sample data again
python -m voltmatch.simulation   # run the 30-day comparison again
python -m pytest                 # run the tests
```

## Example

A 45 km trip with a heavy load needs about 52 km of range.

`Range = 80 x charge x health x temperature factor x load factor`

| Battery | Charge | Health | Estimated range | Decision |
|---|---|---|---|---|
| A | 95% | 95% | 61 km | Suitable, but saved for a longer trip |
| **B** | 100% | 80% | **54 km** | **Chosen** |
| C | 90% | 70% | 43 km | Rejected, not enough range |

## Results

30 simulated days, 50 batteries, 3 stations, average of 10 runs. Each rule gets the same batteries and trip demand.

**Normal day: 20 drivers**

| Rule | Drivers stranded | Trips without trouble | Waiting (min) | Extra swaps | Health lost (points) |
|---|---|---|---|---|---|
| Fullest battery | 130.7 | 3551.6 | 0 | 0 | 1.60 |
| Longest range | 76.7 | 3619.1 | 0 | 0 | **1.41** |
| **VoltMatch** | **10.5** | **3685.4** | 18.6 | 42.5 | 1.73 |

**Overloaded: 32 drivers**

| Rule | Drivers stranded | Trips without trouble | Waiting (min) | Extra swaps | Health lost (points) |
|---|---|---|---|---|---|
| Fullest battery | 1695.8 | 3606.5 | 0 | 0 | 2.13 |
| Longest range | 1738.6 | 3552.6 | 0 | 0 | **2.12** |
| **VoltMatch** | **157.3** | **4755.4** | 28072.7 | 6094.6 | 2.62 |

VoltMatch strands far fewer drivers. The cost is some waiting and extra swaps, which become large when there are too few batteries.

## Known limits

- **Battery wear is not better yet.** VoltMatch uses batteries more deeply, so they lose slightly more health than with the simpler rules. This is the next thing to improve.
- The range and wear formulas are simple assumptions, not measurements.
- Battery health is given in the data, not estimated from sensor readings.

## Files

| File | Purpose |
|---|---|
| `app.py` | Dashboard: Swap, Station and Results screens |
| `voltmatch/model.py` | Range estimate and safety margin |
| `voltmatch/matcher.py` | Battery choice, reasons and backup plan |
| `voltmatch/simulation.py` | 30-day comparison |
| `voltmatch/data.py` | Sample data |
| `tests/` | Automatic tests |

## Roadmap

- [x] Sample data and range calculator
- [x] Matching logic and backup plan
- [x] Saving batteries for later drivers
- [x] 30-day simulation
- [x] Dashboard
- [ ] Reduce battery wear
- [ ] Estimate health from voltage, current and temperature
- [ ] ESP32 live battery readings
- [ ] Demo video and slides

## Team VoltMinds

- Kunal Kumar (team leader): [@kunalbhanu17](https://github.com/kunalbhanu17)
- Sandeep Bansal

AI coding tools were used to help build this project.
