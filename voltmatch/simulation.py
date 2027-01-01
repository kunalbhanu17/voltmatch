"""Compare VoltMatch with two simpler rules over 30 simulated days.

fullest    : give the battery with the highest charge percentage
strongest  : give the battery with the longest estimated range
voltmatch  : safe, best fit, plans for the next drivers, has a backup plan

Every rule gets the same batteries, drivers and trip distances.
Run: python -m voltmatch.simulation
"""
import csv
import heapq
import random
from dataclasses import replace
from pathlib import Path
from statistics import mean

from .data import STATIONS, make_batteries, make_drivers
from .matcher import decide
from .model import (FULL_CHARGE_MIN, LOAD_FACTOR, WEAK_HEALTH, estimate_range,
                    road_km)

RESULTS = Path(__file__).resolve().parent.parent / "results"
RULES = ["fullest", "strongest", "voltmatch"]
SCENARIOS = {"normal": 20, "busy": 32}      # drivers sharing 50 batteries
DAYS, SEEDS = 30, 10
DAY_START, DAY_END = 7 * 60, 21 * 60        # minutes
SPEED_KMPH = 15


def run(rule, n_drivers, seed, days=DAYS):
    rng = random.Random(seed)
    batteries = make_batteries(rng, 50)
    drivers = make_drivers(rng, n_drivers)
    for b in batteries:
        b.uses = 0
    station_by_id = {s.id: s for s in STATIONS}
    updated = {b.id: 0.0 for b in batteries}
    held = {}
    for d, b in zip(drivers, rng.sample(batteries, n_drivers)):
        b.station, b.charge = "out", 0.2
        held[d.id] = b
    start_health = {b.id: b.health for b in batteries}
    out = dict(trips_ok=0, stranded=0, wait_min=0.0, detours=0, extra_swaps=0,
               weak_heavy=0)

    def trip_random(d, day, n):
        # Same luck for every rule: depends only on driver, day and trip number.
        r = random.Random(f"{seed}-{d.id}-{day}-{n}")
        planned = min(60, max(12, d.trip_km * r.gauss(1, 0.12)))
        return planned, r.gauss(1, 0.06), r.gauss(1, 0.05), r.random()

    def charge_all(now):
        for b in batteries:
            if b.station != "out":
                b.charge = min(1, b.charge + (now - updated[b.id]) / FULL_CHARGE_MIN)
                updated[b.id] = now

    def plug_in(d, station, now):
        old = held.pop(d.id, None)
        if old:
            old.station, updated[old.id] = station.id, now

    def hand_over(d, b, station, now):
        plug_in(d, station, now)
        b.station, held[d.id] = "out", b
        b.uses += 1

    queue, tick = [], 0         # time, tie-breaker, driver, day, trip, km left
    eta = {}
    had_trouble = set()         # drivers stranded at some point in this trip
    for day in range(days):
        for i, d in enumerate(drivers):
            t = day * 1440 + DAY_START + random.Random(f"{seed}-{day}-{i}").uniform(0, 150)
            heapq.heappush(queue, (t, tick, i, day, 0, None))
            tick += 1

    while queue:
        now, _, i, day, n, km_left = heapq.heappop(queue)
        if now > day * 1440 + DAY_END:
            continue
        d = drivers[i]
        home = station_by_id[d.station]
        charge_all(now)
        planned, trip_noise, range_noise, pick = trip_random(d, day, n)
        km = km_left if km_left is not None else planned
        request = replace(d, trip_km=km)
        here = [b for b in batteries if b.station == home.id]
        leg, delay, where = km, 0.0, home

        if rule == "voltmatch":
            soon = [o for o in drivers if o.station == d.station and o.id != d.id
                    and now <= eta.get(o.id, -1) <= now + 120]
            dec = decide(request, home, STATIONS, batteries, soon)
            if dec.action == "none":
                out["wait_min"] += 15
                plug_in(d, home, now)       # charge the empty battery meanwhile
                heapq.heappush(queue, (now + 15, tick, i, day, n, km_left))
                tick += 1
                continue
            b = dec.battery
            if dec.action == "wait":
                delay = dec.wait_min
                out["wait_min"] += delay
                b.charge = min(1, b.charge + delay / FULL_CHARGE_MIN)
            elif dec.action == "other_station":
                where = dec.station
                out["detours"] += 1
                delay = road_km(home, where) / SPEED_KMPH * 60
                leg = dec.safe_km
            elif dec.action == "mid_swap":
                leg = min(km, dec.safe_km)
                out["extra_swaps"] += 1
        else:
            if not here:
                out["wait_min"] += 15
                plug_in(d, home, now)       # charge the empty battery meanwhile
                heapq.heappush(queue, (now + 15, tick, i, day, n, km_left))
                tick += 1
                continue
            if rule == "fullest":
                top = max(round(b.charge, 2) for b in here)
                same = [b for b in here if round(b.charge, 2) == top]
                b = same[int(pick * len(same))]
            else:
                b = max(here, key=lambda x: estimate_range(x, d.load))

        hand_over(d, b, where, now + delay)
        if b.health < WEAK_HEALTH and d.load == "heavy":
            out["weak_heavy"] += 1

        real_range = estimate_range(b, d.load) * range_noise
        real_km = leg * trip_noise
        used = min(1, real_km / max(real_range, 0.1))
        # Simple wear: more for deep discharge, heavy load and weak batteries.
        stress = (1 + used) * (1.3 if d.load == "heavy" else 1) * (
            1.3 if b.health < WEAK_HEALTH else 1)
        b.health = max(0.4, b.health - 0.0002 * used * b.charge * stress)
        b.charge *= 1 - used

        finished = not (rule == "voltmatch" and dec.action == "mid_swap"
                        and km - leg > 0.5)
        lost = 0
        if real_km > real_range:
            out["stranded"] += 1
            had_trouble.add(d.id)
            lost = 60               # a stranded driver loses about an hour
        if finished:
            out["trips_ok"] += d.id not in had_trouble
            had_trouble.discard(d.id)
        end = now + delay + real_km / SPEED_KMPH * 60 + lost
        eta[d.id] = end
        heapq.heappush(queue, (end, tick, i, day, n + 1,
                               None if finished else km - leg))
        tick += 1

    out["health_lost_pct"] = 100 * mean(start_health[b.id] - b.health for b in batteries)
    out["max_uses"] = max(b.uses for b in batteries)
    return out


def run_all(seeds=SEEDS, days=DAYS):
    rows = []
    for scenario, count in SCENARIOS.items():
        for rule in RULES:
            runs = [run(rule, count, seed, days) for seed in range(seeds)]
            row = {"scenario": scenario, "rule": rule}
            row.update({k: round(mean(r[k] for r in runs), 2) for k in runs[0]})
            rows.append(row)
    return rows


if __name__ == "__main__":
    rows = run_all()
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / "summary.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(row)
