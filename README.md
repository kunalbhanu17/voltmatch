# VoltMatch

**Smart battery-to-driver matching for EV swap stations**

HackSmart 2.0 | Team VoltMinds | Problem statement: Right Battery, Right Driver

> **Status: in development.** This README describes the plan. Code and test results will be added as they are ready.

## The problem

Batteries at a swap station differ in charge, age and health. Drivers differ in how far they travel and how much load they carry. A weak battery can leave a driver stranded, while giving the strongest battery to a short trip wastes it.

## Our idea

VoltMatch will choose the right battery for each driver at every swap, and keep strong batteries for drivers with longer trips later in the day.

## How it will work

1. **Estimate range** from each battery's charge, health, temperature and age, and the driver's load.
2. **Reject unsafe batteries** that cannot finish the trip with a safety margin.
3. **Pick the best fit** from the batteries that remain.
4. **Plan ahead** by saving strong batteries for expected long trips.
5. **Explain the choice** in one clear line.
6. **Offer a backup** if nothing fits: a nearby station, a short wait or a mid-shift swap.

## Example

A driver needs to travel 45 km with a heavy load. With a 15% safety margin, the battery needs about 52 km of range.

This example assumes that a new, full battery gives 80 km and that a heavy load reduces range by 15%.

`Range = 80 x charge x health x load factor`

| Battery | Charge | Health | Estimated range | Decision |
|---|---|---|---|---|
| A | 95% | 95% | 61 km | Suitable, but saved for a longer trip |
| **B** | 100% | 80% | **54 km** | **Chosen** |
| C | 90% | 70% | 43 km | Rejected, not enough range |

## Planned tools

- Python
- Streamlit for the dashboard
- CSV files for the sample data

## Roadmap

- [ ] Sample data and range calculator
- [ ] Matching logic and backup plan
- [ ] Saving batteries for later drivers
- [ ] 30-day simulation against a "give the fullest battery" method
- [ ] Dashboard
- [ ] Demo video and slides

## Data

The project will use simulated data, not real Battery Smart data.

## Team VoltMinds

- Kunal Kumar (team leader): [@kunalbhanu17](https://github.com/kunalbhanu17)
