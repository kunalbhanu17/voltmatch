"""Create, save and load the made-up sample data."""
import csv
import random
from dataclasses import asdict, fields
from pathlib import Path

from .model import Battery, Driver, Station

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STATIONS = [Station("S1", "Station A", 0, 0),
            Station("S2", "Station B", 2.5, 1.5),
            Station("S3", "Station C", 1.0, 3.5)]
NAMES = ["Ravi", "Amit", "Suresh", "Imran", "Deepak", "Mohan", "Vijay", "Arjun",
         "Salim", "Rakesh", "Pooja", "Manoj", "Sunita", "Karan", "Ajay", "Naveen",
         "Gopal", "Farhan", "Lokesh", "Hari"]


def make_batteries(rng, count):
    out = []
    for i in range(count):
        age = rng.uniform(0, 4)
        health = min(1, max(0.60, 1 - 0.08 * age + rng.gauss(0, 0.04)))
        out.append(Battery(f"B{i + 1:02d}", STATIONS[i % 3].id,
                           round(rng.uniform(0.35, 1), 2), round(health, 2),
                           round(rng.uniform(22, 44), 1), round(age, 1),
                           rng.randint(5, 40)))
    return out


def make_drivers(rng, count):
    return [Driver(f"D{i + 1:02d}", NAMES[i] if i < len(NAMES) else f"Driver {i + 1}",
                   STATIONS[i % 3].id, round(rng.uniform(20, 55)),
                   rng.choice(["light", "medium", "heavy"]))
            for i in range(count)]


def save(items, name):
    DATA_DIR.mkdir(exist_ok=True)
    with open(DATA_DIR / name, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, [x.name for x in fields(items[0])])
        writer.writeheader()
        writer.writerows(asdict(i) for i in items)


def load(cls, name):
    with open(DATA_DIR / name, newline="", encoding="utf-8") as f:
        return [cls(**{x.name: x.type(row[x.name]) for x in fields(cls)})
                for row in csv.DictReader(f)]


def load_all():
    return (load(Station, "stations.csv"), load(Driver, "drivers.csv"),
            load(Battery, "batteries.csv"))


if __name__ == "__main__":
    rng = random.Random(7)
    save(STATIONS, "stations.csv")
    save(make_drivers(rng, 20), "drivers.csv")
    save(make_batteries(rng, 50), "batteries.csv")
    print("Saved sample data in", DATA_DIR)
