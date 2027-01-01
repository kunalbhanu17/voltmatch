"""The decision: which battery should this driver get, and why?"""
from dataclasses import dataclass, replace

from .model import (BASE_MARGIN, FULL_CHARGE_MIN, LOAD_FACTOR, MARGIN_PER_YEAR,
                    WEAK_HEALTH, estimate_range, is_safe, needed_range, road_km)

MAX_WAIT_MIN = 15           # longest wait we will suggest
MAX_DETOUR_KM = 5           # farthest station we will suggest
WEAK_HEAVY_PENALTY = 15     # "cost" in km of a weak battery on a heavy load
USE_PENALTY = 0.5           # "cost" in km of each extra use above average


@dataclass
class Decision:
    action: str             # give, wait, other_station, mid_swap or none
    battery: object = None
    station: object = None
    wait_min: int = 0
    range_km: float = 0
    safe_km: float = 0
    reason_en: str = ""
    reason_hi: str = ""


def _strength(battery):
    """Longest light-load trip this battery can safely do."""
    return estimate_range(battery, "light") / (
        1 + BASE_MARGIN + MARGIN_PER_YEAR * battery.age_years)


def count_covered(batteries, upcoming):
    """How many upcoming drivers could the remaining batteries serve?

    Weakest battery that works goes to the easiest trip first.
    """
    needs = sorted(d.trip_km / LOAD_FACTOR[d.load] for d in upcoming)
    covered = 0
    for strength in sorted(_strength(b) for b in batteries):
        if covered < len(needs) and strength >= needs[covered]:
            covered += 1
    return covered


def choose(driver, batteries, upcoming=()):
    """Best safe battery, or None.

    1. Keep only batteries that can finish the trip safely.
    2. Prefer choices that leave enough for the drivers coming next.
    3. Among those, waste the least range and share wear fairly.
    """
    safe = [b for b in batteries if is_safe(b, driver.trip_km, driver.load)]
    if not safe:
        return None
    average_uses = sum(b.uses for b in batteries) / len(batteries)

    def score(b):
        rest = [x for x in batteries if x is not b]
        spare = estimate_range(b, driver.load) - needed_range(b, driver.trip_km)
        cost = spare + USE_PENALTY * max(0, b.uses - average_uses)
        if b.health < WEAK_HEALTH and driver.load == "heavy":
            cost += WEAK_HEAVY_PENALTY
        return (-count_covered(rest, upcoming), cost, b.id)

    return min(safe, key=score)


def _wait_needed(battery, driver):
    """Minutes of charging until this battery is safe, or None."""
    now = estimate_range(battery, driver.load)
    if battery.charge <= 0:
        return None
    target = battery.charge * needed_range(battery, driver.trip_km) / now
    if target > 1:
        return None
    return max(1, int((target - battery.charge) * FULL_CHARGE_MIN) + 1)


def decide(driver, station, stations, batteries, upcoming=()):
    """Full decision, including the backup plan when nothing fits."""
    here = [b for b in batteries if b.station == station.id]
    trip = driver.trip_km

    best = choose(driver, here, upcoming)
    if best:
        rng = estimate_range(best, driver.load)
        stronger = sum(estimate_range(b, driver.load) > rng for b in here)
        en = (f"Battery {best.id}: {rng:.0f} km range covers the {trip:.0f} km "
              f"trip with a safe margin.")
        hi = (f"बैटरी {best.id}: {rng:.0f} किमी की रेंज, {trip:.0f} किमी की "
              f"यात्रा के लिए सुरक्षित है।")
        if stronger:
            en += f" {stronger} stronger kept for longer trips."
            hi += f" {stronger} ज़्यादा दमदार बैटरी लंबी यात्राओं के लिए बचाई गई।"
        return Decision("give", best, station, range_km=rng, safe_km=trip,
                        reason_en=en, reason_hi=hi)

    # Backup 1: a short wait while a battery charges.
    waits = [(w, b) for b in here if (w := _wait_needed(b, driver))]
    if waits:
        wait, b = min(waits, key=lambda item: (item[0], item[1].id))
        if wait <= MAX_WAIT_MIN:
            return Decision(
                "wait", b, station, wait_min=wait,
                range_km=estimate_range(b, driver.load), safe_km=trip,
                reason_en=f"Wait {wait} min: battery {b.id} will then cover "
                          f"the {trip:.0f} km trip safely.",
                reason_hi=f"{wait} मिनट रुकें: फिर बैटरी {b.id} {trip:.0f} किमी "
                          f"की यात्रा के लिए सुरक्षित होगी।")

    # Backup 2: a nearby station that has a safe battery.
    others = sorted((s for s in stations if s.id != station.id),
                    key=lambda s: road_km(station, s))
    for s in others:
        detour = road_km(station, s)
        if detour > MAX_DETOUR_KM:
            break
        # The driver may have to come back, so the detour is added to the trip.
        longer = replace(driver, trip_km=trip + detour)
        b = choose(longer, [x for x in batteries if x.station == s.id])
        if b:
            return Decision(
                "other_station", b, s,
                range_km=estimate_range(b, driver.load), safe_km=trip + detour,
                reason_en=f"No safe battery here. {s.name} ({detour:.1f} km "
                          f"away) has battery {b.id}.",
                reason_hi=f"यहाँ सुरक्षित बैटरी नहीं है। {s.name} ({detour:.1f} "
                          f"किमी दूर) पर बैटरी {b.id} उपलब्ध है।")

    # Backup 3: start with the strongest battery and plan a swap on the way.
    if here:
        b = max(here, key=_strength)
        safe_km = _strength(b) * LOAD_FACTOR[driver.load]
        if safe_km >= 8:
            return Decision(
                "mid_swap", b, station,
                range_km=estimate_range(b, driver.load), safe_km=safe_km,
                reason_en=f"No battery covers the full trip. Take {b.id} and "
                          f"swap again within {safe_km:.0f} km.",
                reason_hi=f"कोई बैटरी पूरी यात्रा के लिए काफ़ी नहीं है। {b.id} लें और "
                          f"{safe_km:.0f} किमी के अंदर दोबारा बदलें।")

    return Decision(
        "none",
        reason_en="No usable battery right now. Please wait while batteries charge.",
        reason_hi="अभी कोई बैटरी उपलब्ध नहीं है। कृपया चार्ज होने तक रुकें।")
