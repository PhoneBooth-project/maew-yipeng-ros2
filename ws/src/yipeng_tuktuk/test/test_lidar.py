"""The LiDAR: distances one can work out by hand, and the true town."""
import math, time
from pathlib import Path
import numpy as np, pytest
from yipeng_city.town import Town
from yipeng_tuktuk.lidar import FAR, MAST, RINGS, TURN, UP, Lidar, Memory

DATA = Path(__file__).resolve().parents[2] / 'yipeng_city/data'


class Yard:
    """Open ground, a wall 10 m ahead (1.6 m high) and a house behind it, 20 m ahead (12 m high)."""
    dir = DATA; shores = None
    town = dict(houses=[[12., 0, [20, -40, 30, -40, 30, 40, 20, 40]]], solids=[dict(top=1.6, ring=[10, -40, 10.2, -40, 10.2, 40, 10, 40])], trees=[], lamps=[])


@pytest.fixture(scope='module')
def town(): return Town(DATA)


def ahead(p):
    """Only the beams that go straight ahead."""
    return p[(np.abs(p[:, 1]) < 1e-3) & (p[:, 0] > 0)]


def test_wall_in_front_house_behind_it():
    """From 2.12 m up one looks over a wall of 1.6 m, 10 m away: of the house 10 m behind it one sees what is higher than 1.08 m, and no ground between them."""
    p, still = Lidar(Yard).look(-MAST[0], 0, 0); q = ahead(p); z = q[:, 2] + MAST[1]; wall, house = np.abs(q[:, 0] - 10) < .15, np.abs(q[:, 0] - 20) < .15
    assert wall.any() and house.any() and still.all() and z[wall].max() < 1.62 and z[house].min() > 1. and not ((q[:, 0] > 10.3) & (z < .1)).any()


def test_ground_rings():
    p, _ = Lidar(Yard).look(-MAST[0], 0, math.pi); q = ahead(p); g = np.sort(q[:, 0]); want = np.sort([MAST[1] / math.tan(-u) for u in UP if u < 0 and MAST[1] / math.tan(-u) < FAR])
    assert len(g) == len(want) and np.abs(g - want).max() < .15 and np.abs(q[:, 2] + MAST[1]).max() < .05


def test_sees_vehicles_and_says_they_move():
    p, still = Lidar(Yard).look(-MAST[0], 0, 0, [(-8., 0., 0., 4., 2., 1.5)]); q = p[~still]; assert len(q) > 5 and abs(q[:, 0].max() + 6) < .3 and (q[:, 2] + MAST[1] < 1.6).all()


def test_the_town(town):
    """In the square before the gate: every point lies on something, and it is quick enough for eight turns a second."""
    l = Lidar(town); l.look(806, -60.5, math.pi); t = time.perf_counter()
    for _ in range(10): p, still = l.look(806, -60.5, math.pi)
    took = (time.perf_counter() - t) / 10; print(f'{len(p)} points, {took * 1000:.1f} ms'); assert 4000 < len(p) <= RINGS * TURN and took < .06 and np.isfinite(p).all() and (p[:, 2] + MAST[1] > -.2).all()
    w = np.stack([806 - MAST[0] - p[:, 0], -60.5 - p[:, 1]], 1); high = p[:, 2] + MAST[1] > .3; seg = town.walls   # turned half around: ahead is west
    a, d = seg[:, :2], seg[:, 2:] - seg[:, :2]; far = []
    for q in w[high & (np.hypot(p[:, 0], p[:, 1]) < 40) & (p[:, 2] + MAST[1] < 3.2)][::15]: k = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1); far.append(np.hypot(*(a + d * k[:, None] - q).T).min())
    assert max(far) < .15


def test_memory_keeps_one_point_a_cube():
    m = Memory(.5); rng = np.random.default_rng(1); p = np.concatenate([rng.uniform(-5, 5, (20000, 3)), np.ones((20000, 1))], 1).astype(np.float32); m.add(p); assert m.merge() and not m.merge()
    assert 7000 < len(m.points) <= 20 ** 3; m.add(p); assert not m.merge()


def test_memory_forgets_the_oldest():
    m = Memory(1., 100); line = lambda a, b: np.array([[x + .5, 0, 0, 1] for x in range(a, b)], np.float32); m.add(line(0, 80)); m.merge(); m.add(line(80, 150)); assert m.merge() and len(m.points) == 100 and m.points[:, 0].min() > 49
