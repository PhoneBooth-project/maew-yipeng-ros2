"""The guide: ways and driving, with the true town, without ROS. The long rides are in tools/robots.py."""
import math
from pathlib import Path
import numpy as np, pytest
from yipeng_city.town import Town, box_edges
from yipeng_guide.drive import NOSE, Driver, boxes, unknown
from yipeng_guide.plan import KEEP, NoWay, Planner
from yipeng_tuktuk.body import AXLE, LONG, SCAN_X, WIDE, Body, touch

SQUARE = (806., -60.5, math.pi)


@pytest.fixture(scope='module')
def town(): return Town(Path(__file__).resolve().parents[2] / 'yipeng_city/data')
@pytest.fixture(scope='module')
def planner(town): return Planner(town)


def ride(town, way, start, seconds, lights=None, others=lambda t: [], crates=(), look=True, each=None, flow=lambda x, y: None):
    """Closes the loop: body, scanner, driver. Gives body, driver and the time."""
    b = Body(town, *start)
    if len(crates): b.walls = type(b.walls)(np.concatenate([town.walls, *crates]))
    d, cmd, seen, t = Driver(way, flow), (0., 0.), None, 0.
    for k in range(round(seconds / .05)):
        now = others(t); b.others = [o[:5] for o in now]
        if k % 2 == 0:
            if look:
                r = b.scan(); ok = np.isfinite(r); a = b.angles[ok] + b.yaw; seen = np.stack([b.x + SCAN_X * math.cos(b.yaw) + r[ok] * np.cos(a), b.y + SCAN_X * math.sin(b.yaw) + r[ok] * np.sin(a)], 1)
            cmd = d.step(.1, (b.x, b.y, b.yaw), b.v, now, lights, seen)
            if each: each(t, b, d)
            if d.state in ('arrived', 'lost') and abs(b.v) < .05: break
        b.step(.05, *cmd); t += .05
    return b, d, t, seen


def test_through_the_gate(town, planner):
    k = town.places['thaphae']['kerb']; w = planner.plan(SQUARE, k[:2], k[2]); i = int(np.abs(w.p[:, 0] - 775.6).argmin())
    assert -60.9 < w.p[i][1] < -58.1 and w.room.min() > .4 and w.length < 70
    b, d, t, _ = ride(town, w, SQUARE, 60); assert d.state == 'arrived' and b.contacts == 0 and math.hypot(b.x - k[0], b.y - k[1]) < 1


@pytest.mark.parametrize('place', ['somphet', 'threekings', 'chiangmaigate', 'suandokgate', 'phantao'])
def test_ways_touch_nothing(town, planner, place):
    k = town.places[place]['kerb']; w = planner.plan(SQUARE, k[:2], k[2]); assert w.room.min() >= .1 and len(w.p) == len(w.top) == len(w.dir) == len(w.yaw)
    for a, b in w.pieces: assert w.top[b] == 0 and len(set(w.dir[a + 1:b + 1])) == 1   # it stands still where it turns back
    ahead = np.stack([np.cos(w.yaw), np.sin(w.yaw)], 1)[1:-1]; step = (w.p[2:] - w.p[:-2]) * w.dir[1:-1, None]; turned = (step * ahead).sum(1) < 0
    assert turned.sum() <= 2 * (len(w.pieces) - 1)   # the nose looks along the way


def test_nowhere_says_so(town, planner):
    with pytest.raises(NoWay): planner.plan(SQUARE, tuple(np.mean(np.reshape(town.town['houses'][4000][2], (-1, 2)), 0)))


def test_where_it_stands_already(planner):
    """Asked to go where it is: it says so, and nothing breaks."""
    with pytest.raises(NoWay): planner.plan(SQUARE, SQUARE[:2], SQUARE[2])


def test_waits_at_red(town, planner):
    k = town.places['siphum']['kerb']; w = planner.plan(SQUARE, k[:2], k[2]); assert w.stops
    s, key = w.stops[0]; i = max(0, int(np.searchsorted(w.s, s)) - 80); start = (w.p[i][0] + AXLE * math.cos(w.yaw[i]), w.p[i][1] + AXLE * math.sin(w.yaw[i]), w.yaw[i]); clock = [0.]; far = []
    lamp = lambda c, a, b: (0, 9.) if clock[0] < 25 else (2, 9.)
    def each(t, b, d): clock[0] = t; far.append((t, d.s + NOSE - s))
    way = planner.plan(start, k[:2], k[2]); s = way.stops[0][0]; b, d, t, _ = ride(town, way, start, 45, lamp, each=each)
    assert max(q for t, q in far if t < 25) < .1, 'the nose went over the line at red'
    assert max(q for t, q in far if t < 25) > -3, 'it stopped far too early'
    assert max(q for t, q in far) > 5, 'it did not go on at green'


def test_crate_nobody_knows_about(town, planner):
    k = town.places['thaphae']['kerb']; w = planner.plan(SQUARE, k[:2], k[2]); i = 26; crate = box_edges(w.p[i][0], w.p[i][1], .3, 1., 1.)
    b, d, t, seen = ride(town, w, SQUARE, 25, crates=[crate]); assert d.state == 'blocked' and b.contacts == 0 and abs(b.v) < .05
    again = planner.plan((b.x, b.y, b.yaw), k[:2], k[2], unknown(d, [], seen))   # and with what the laser saw there is a way around
    b2, d2, _, _ = ride(town, again, (b.x, b.y, b.yaw), 60, crates=[crate]); assert d2.state == 'arrived' and b2.contacts == 0


def test_gives_way_to_who_comes_from_the_side(town, planner):
    k = town.places['somphet']['kerb']; w = planner.plan(SQUARE, k[:2], k[2]); lane = 768.5   # a car that comes up the street before the gate, straight on
    for first in (0., 2., 4., 6., 8., 10., 12.):
        car = lambda t: [(lane, -150 + 11 * (t - first), math.pi / 2, 4.64, 2.16, 11.)]
        b, d, t, _ = ride(town, w, SQUARE, 30, others=car, flow=planner.heading); assert b.contacts == 0, f'car {first} s later: hit'


def test_backs_up_when_two_stand_nose_to_nose(town, planner):
    """A car stands across its way, right before its nose, and waits for it; it goes on only when the tuk-tuk has backed off."""
    k = town.places['somphet']['kerb']; w = planner.plan(SQUARE, k[:2], k[2]); b, d, _, _ = ride(town, w, SQUARE, 13); i = d.i; assert d.state == 'driving' and i > 20
    x, y = d.cx[i + 7], d.cy[i + 7]; car = (x, y, w.yaw[i] + math.pi / 2, 4.64, 2.16, 0.); d.state = 'behind'; second = Driver(planner.back(w, i), planner.heading); assert len(second.way.pieces) == 2 and second.way.dir[1] < 0
    start = (b.x, b.y, b.yaw); gone = lambda t: [] if t > 6 else [car]; b2, d2, t, _ = ride(town, second.way, start, 25, others=gone, flow=planner.heading); assert b2.contacts == 0 and d2.piece == 1 and d2.i > 12


def test_keeps_behind_a_slow_one(town, planner):
    k = town.places['somphet']['kerb']; w = planner.plan(SQUARE, k[:2], k[2]); d0 = Driver(w)
    def slow(t): i = min(len(w.p) - 1, int((60 + 3 * t) * 2)); return [(d0.cx[i], d0.cy[i], w.yaw[i], 4.64, 2.16, 3.)]
    b, d, t, _ = ride(town, w, SQUARE, 60, others=slow); assert b.contacts == 0 and d.state == 'behind' and 2.2 < b.v < 3.8


def test_looks_over_its_shoulder(town, planner):
    """It changes to the lane on the left while faster ones pass there: chetlin's way does that on the southern moat road."""
    from yipeng_guide.plan import Way
    t = max((t for t in planner.lanes if t.lane == 2 and len(t.sisters) == 2), key=lambda t: t.len); left = t.sisters[0]; u = np.linspace(0, 1, len(t.p)); w = np.clip((u * t.len - 60) / 16, 0, 1)[:, None]
    line = np.stack([np.interp(u, np.linspace(0, 1, len(left.p)), left.p[:, k]) for k in (0, 1)], 1); way = Way(t.p * (1 - w) + line * w, np.ones(len(t.p)), np.full(len(t.p), 9.)); way.top[-20:] = np.linspace(9, 0, 20)
    start = (way.p[4][0] + AXLE * math.cos(way.yaw[4]), way.p[4][1] + AXLE * math.sin(way.yaw[4]), way.yaw[4])
    for late in np.arange(-3, 6, .5):   # a car at 11 m/s in the left lane, a little earlier or later
        def car(q): s = 11 * (q + late); x, y = left.at(s); a, b = left.at(s + 1); return [(x, y, math.atan2(b - y, a - x), 4.64, 2.16, 11.)] if 0 < s < left.len - 2 else []
        b, d, q, _ = ride(town, way, start, 16, others=car, look=False, flow=planner.heading); assert b.contacts == 0, f'car {late} s: hit at {q:.1f} s'


def test_boxes_agree_with_touch():
    rng = np.random.default_rng(3); x, y, a = rng.uniform(-5, 5, 400), rng.uniform(-5, 5, 400), rng.uniform(-4, 4, 400); o = (1., .5, .7, 4.6, 2.1)
    assert (boxes(x, y, a, o, LONG, WIDE) == [touch((u, v, w, LONG, WIDE), o) for u, v, w in zip(x, y, a)]).all()
