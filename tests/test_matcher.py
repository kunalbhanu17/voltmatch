from voltmatch.matcher import choose, count_covered, decide
from voltmatch.model import Battery, Driver, Station, estimate_range, is_safe

A = Station("S1", "Station A", 0, 0)
B = Station("S2", "Station B", 2, 0)


def bat(id, charge, health, station="S1", uses=0):
    return Battery(id, station, charge, health, 30, 0, uses)


def driver(km, load="heavy"):
    return Driver("D1", "Ravi", "S1", km, load)


def test_readme_example():
    a, b, c = bat("A", .95, .95), bat("B", 1, .80), bat("C", .90, .70)
    assert [round(estimate_range(x, "heavy")) for x in (a, b, c)] == [61, 54, 43]
    assert not is_safe(c, 45, "heavy")
    assert choose(driver(45), [a, b, c]) is b


def test_weak_battery_avoids_heavy_load():
    weak, good = bat("W", 1, .70), bat("G", .80, .95)
    assert choose(driver(30), [weak, good]) is good
    assert choose(driver(30, "light"), [weak, good]) is weak


def test_next_driver_comes_before_sharing_wear():
    small, strong = bat("S", 1, .80, uses=100), bat("L", 1, 1)
    nxt = [Driver("D2", "Amit", "S1", 55, "heavy")]
    assert choose(driver(40), [small, strong]) is strong
    assert choose(driver(40), [small, strong], nxt) is small
    assert count_covered([small], nxt) == 0


def test_short_wait():
    d = decide(driver(45), A, [A], [bat("A", .78, .95)])
    assert d.action == "wait" and 0 < d.wait_min <= 15


def test_other_station():
    d = decide(driver(45), A, [A, B], [bat("A", .3, .9), bat("B", 1, 1, "S2")])
    assert d.action == "other_station" and d.battery.id == "B"


def test_mid_swap_and_none():
    d = decide(driver(60), A, [A], [bat("A", 1, .8)])
    assert d.action == "mid_swap" and d.safe_km < 60
    assert decide(driver(60), A, [A], []).action == "none"
