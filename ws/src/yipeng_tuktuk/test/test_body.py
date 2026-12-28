"""The body of the tuk-tuk: does it drive, stop, turn and bump like three wheels? No ROS needed."""
import math
from pathlib import Path
import numpy as np, pytest
from yipeng_city.town import Town
from yipeng_tuktuk.body import AXLE, BASE, LOCK, LONG, SCAN_X, WIDE, Body, touch

DATA = Path(__file__).resolve().parents[2] / 'yipeng_city/data'


class Yard:
    """An empty yard with one wall 20 m to the east, x = 20."""
    walls = np.array([[20., -50., 20., 50.]]); shores = np.array([[-30., -50., -30., 50.]])


def drive(b, seconds, v, w=0., dt=.02):
    for _ in range(round(seconds / dt)): b.step(dt, v, w)


def test_gathers_speed_and_stops():
    b = Body(Yard, -20, 0, 0); drive(b, 2, 5); assert b.v == pytest.approx(5, abs=.05) and b.y == pytest.approx(0, abs=1e-6)
    x = b.x; drive(b, 1, 0); assert b.v == 0 and .8 < b.x - x < 2.2   # 5 m/s with 9.5 m/s2: 1.3 m


def test_cannot_turn_on_the_spot():
    b = Body(Yard, 0, 0, 0); drive(b, 2, 0, 1.); assert (b.x, b.y, b.yaw) == (0, 0, 0)


def test_turning_circle():
    b = Body(Yard, 0, 0, 0); track = []
    for _ in range(900): b.step(.02, 2, 9.); track.append((b.x - AXLE * math.cos(b.yaw), b.y - AXLE * math.sin(b.yaw)))
    p = np.array(track[300:]); r = np.ptp(p[:, 0]) / 2; assert r == pytest.approx(BASE / math.tan(LOCK), rel=.03) and b.contacts == 0   # of the rear axle


def test_follows_a_gentle_command():
    b = Body(Yard, 0, 0, 0); drive(b, 2, 2, .3); assert b.w == pytest.approx(.3, abs=.02)


def test_wall_stops_it_once_and_lets_it_go():
    b = Body(Yard, 10, 0, 0); drive(b, 4, 6)
    assert b.contacts == 1 and b.what == 'wall' and b.v == 0 and b.x + LONG / 2 <= 20 and b.x + LONG / 2 > 19.7
    drive(b, 1, 6); assert b.contacts == 1   # leaning on it is still the same touch
    drive(b, 2, -2); assert b.x < 17 and not b.touching
    drive(b, 3, 6); assert b.contacts == 2


def test_does_not_drive_into_the_water():
    b = Body(Yard, -22, 0, math.pi); drive(b, 4, 5); assert b.what == 'water' and b.x - LONG / 2 >= -30


def test_vehicle_in_the_way():
    b = Body(Yard, 0, 0, 0); b.others = [(8., 0., 0., 4.64, 2.16)]; drive(b, 3, 5)
    assert b.contacts == 1 and b.what == 'vehicle' and not touch((b.x, b.y, b.yaw, LONG, WIDE), b.others[0])


def test_scanner():
    b = Body(Yard, 5, 0, 0); r = b.scan(); k = len(r) // 2
    assert r[k] == pytest.approx(20 - 5 - SCAN_X, abs=.05)
    a = b.angles[k + 40]; assert r[k + 40] == pytest.approx((20 - 5 - SCAN_X) / math.cos(a), abs=.08)
    assert np.isinf(r[0]) and np.isinf(r[-1])   # nothing behind it
    b.others = [(12., 0., 0., 2., 2.)]; assert b.scan()[k] == pytest.approx(11 - 5 - SCAN_X, abs=.05)


def test_stands_free_in_the_square():
    t = Town(DATA); b = Body(t, 806., -60.5, math.pi); assert b.clearance() > .8 and not b._hits(b.x, b.y, b.yaw)
