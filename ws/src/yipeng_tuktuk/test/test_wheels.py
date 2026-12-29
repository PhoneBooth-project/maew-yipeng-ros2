import math
import pytest
from yipeng_tuktuk.body import AXLE, BASE
from yipeng_tuktuk.wheels import Wheels


def ride(w, v=5., steer=0., seconds=20., dt=.02, at=(10., 20., .7)):
    """A true ride on a circle or a straight line, rear axle first; returns where the middle ends."""
    x, y, a = at; rx, ry = x - AXLE * math.cos(a), y - AXLE * math.sin(a)
    for _ in range(round(seconds / dt)):
        da = v * dt * math.tan(steer) / BASE; rx += v * dt * math.cos(a + da / 2); ry += v * dt * math.sin(a + da / 2); a += da
        w.step(rx + AXLE * math.cos(a), ry + AXLE * math.sin(a), a)
    return rx + AXLE * math.cos(a), ry + AXLE * math.sin(a), a


@pytest.mark.parametrize('v,steer', [(5, 0), (5, .3), (2, -.6), (-2, .4)])
def test_without_faults_the_wheels_are_right(v, steer):
    at = (10., 20., .7); w = Wheels(*at, 0, 0, 0, 0); true = ride(w, v, steer, at=at)
    assert (w.x, w.y) == pytest.approx(true[:2], abs=1e-3) and math.remainder(w.yaw - true[2], 2 * math.pi) == pytest.approx(0, abs=1e-6)


def test_large_tyres_make_the_way_longer():
    w = Wheels(0, 0, 0, .01, 0, 0, 0); ride(w, at=(0, 0, 0)); assert w.x == pytest.approx(101., abs=1e-6) and w.y == 0


def test_a_crooked_fork_bends_a_straight_road():
    w = Wheels(0, 0, 0, 0, math.radians(.1), 0, 0); ride(w, at=(0, 0, 0)); assert w.yaw == pytest.approx(100 * math.tan(math.radians(.1)) / BASE, rel=1e-3) and w.y > 3


def test_standing_still_and_being_lifted_count_nothing():
    w = Wheels(0, 0, 0); [w.step(0, 0, 0) for _ in range(500)]; w.jump(50, 50, 1); w.step(50, 50, 1); assert (w.x, w.y, w.yaw) == (0, 0, 0)


def test_the_same_seed_gives_the_same_ride():
    a, b, c = Wheels(0, 0, 0, seed=3), Wheels(0, 0, 0, seed=3), Wheels(0, 0, 0, seed=4)
    for w in (a, b, c): ride(w, at=(0, 0, 0))
    assert (a.x, a.y) == (b.x, b.y) != (c.x, c.y)


def test_what_the_tape_measure_found_is_taken_off_again():
    w = Wheels(0, 0, 0, .01, math.radians(.1), 0, 0, book_size=.01, book_fork=math.radians(.1)); true = ride(w, 5, .1, at=(0, 0, 0)); assert (w.x, w.y) == pytest.approx(true[:2], abs=.12)
