"""Battery, driver and station, plus the range estimate.

All constants are simple assumptions for simulated data. They are not
measurements from real batteries.
"""
from dataclasses import dataclass

FULL_RANGE_KM = 80          # range of a new, fully charged battery
BASE_MARGIN = 0.15          # every trip needs at least 15% spare range
MARGIN_PER_YEAR = 0.01      # older batteries are less predictable
LOAD_FACTOR = {"light": 1.00, "medium": 0.92, "heavy": 0.85}
WEAK_HEALTH = 0.75          # below this, avoid heavy loads
FULL_CHARGE_MIN = 180       # minutes to charge from 0% to 100%


@dataclass
class Battery:
    id: str
    station: str
    charge: float           # 0 to 1
    health: float           # 0 to 1 (1 = like new)
    temp_c: float
    age_years: float
    uses: int = 0           # swaps this month, used to share wear fairly


@dataclass
class Driver:
    id: str
    name: str
    station: str
    trip_km: float          # expected distance until the next swap
    load: str               # light, medium or heavy


@dataclass
class Station:
    id: str
    name: str
    x_km: float
    y_km: float


def temp_factor(temp_c):
    """Cold and very hot batteries give less range."""
    if temp_c < 15:
        return max(0.80, 1 - 0.01 * (15 - temp_c))
    if temp_c > 40:
        return max(0.85, 1 - 0.01 * (temp_c - 40))
    return 1.0


def estimate_range(battery, load):
    """Range in km = full range x charge x health x temperature x load."""
    return (FULL_RANGE_KM * battery.charge * battery.health
            * temp_factor(battery.temp_c) * LOAD_FACTOR[load])


def needed_range(battery, trip_km):
    """Trip distance plus the safety margin for this battery's age."""
    return trip_km * (1 + BASE_MARGIN + MARGIN_PER_YEAR * battery.age_years)


def is_safe(battery, trip_km, load):
    return estimate_range(battery, load) >= needed_range(battery, trip_km)


def road_km(a, b):
    """Rough road distance: straight line x 1.3."""
    return 1.3 * ((a.x_km - b.x_km) ** 2 + (a.y_km - b.y_km) ** 2) ** 0.5
