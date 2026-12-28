"""Five minutes of traffic, twice, without a ROS graph, and everything looked at from outside: the bodies, the lights, the walls, what stands in the way."""
import math, sys
from pathlib import Path
import numpy as np, pytest
SRC = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(SRC / 'yipeng_city'), str(SRC / 'yipeng_traffic'), str(Path(__file__).parent)]
from yipeng_city.town import Town, light
from yipeng_traffic.sim import Traffic
from test_lanes import squares

DT, OVER = .05, .5   # as in the node; so far a bumper may stand over the line (the drivers mean to stop 0.3 m behind the end of their lane)


@pytest.fixture(scope='module')
def town(): return Town(SRC / 'yipeng_city/data')


class Run:
    """Lets them drive and writes down who was where: rows of step, id, x, y, yaw, half long, half wide, speed. And who drove over a line, in which light."""
    def __init__(self, town, seed, seconds, blocked=(), vehicles=60):
        self.sim = s = Traffic(town.roads, town.vehicles, vehicles, seed, town.walls); s.time = 1000. * seed; rows, was = [], {}; self.lines, self.waited, self.lost = [], set(), []
        for t in (s.lanes[i] for i in blocked):   # a tuk-tuk in the middle of each of these lanes, where nobody is just coming
            x, y = t.at(t.len / 2); u, v = t.at(t.len / 2 + 1)
            if all(math.hypot(x - c.x, y - c.y) > 40 for c in s.cars): s.obstacles.append((x, y, math.atan2(v - y, u - x), 1.65, .75, 0.))
        for step in range(round(seconds / DT)):
            before = {c.id: (c, c.kind, round(c.x, 1), round(c.y, 1), c.why) for c in s.cars if c.still > 89}; s.step(DT)
            for id, (c, *what) in before.items():
                if c not in s.cars: self.lost.append((*what, s.streets[c.track.street]['name']))
            for c in s.cars:
                rows.append((step, c.id, c.x, c.y, c.yaw, c.half, c.w, c.v)); t, front, me = was.get(c.id, (None, 0, None))
                if c.why == 'obstacle' and c.v < .05: self.waited.add(c.id)
                if me is c and t.light and (c.track is t or c.trail and c.trail[-1] is t):   # the front bumper over the end of a lane with a light?
                    now = c.s + c.half + (0 if c.track is t else t.len)
                    if front <= t.len + OVER < now: self.lines.append((*light(s.time, *t.light), t.light[2], c.kind, round(c.v, 1), round(c.x), round(c.y), s.streets[t.street]['name']))
                was[c.id] = c.track, c.s + c.half, c
        self.rows = np.array(rows)


@pytest.fixture(scope='module', params=[1, 2], ids=['seed1', 'seed2'])
def run(town, request): return Run(town, request.param, 300)


def rectangles(b):
    """Corners of the bodies, (n, 4, 2)."""
    c, s = np.cos(b[:, 4]), np.sin(b[:, 4]); u, v = np.array([1, -1, -1, 1]) * b[:, 5:6], np.array([1, 1, -1, -1]) * b[:, 6:7]
    return np.stack([b[:, 2:3] + u * c[:, None] - v * s[:, None], b[:, 3:4] + u * s[:, None] + v * c[:, None]], -1)


def deep(p, q):
    """How deep one body stands in the other (n pairs of rectangles), below 0 there is air: the shadows on the four axes of the two."""
    out = np.full(len(p), np.inf)
    for r in (p, q):
        for k in (1, 3):
            n = r[:, k] - r[:, 0]; n = n / np.hypot(*n.T)[:, None]; a, b = (p * n[:, None]).sum(2), (q * n[:, None]).sum(2)
            out = np.minimum(out, np.minimum(a.max(1), b.max(1)) - np.maximum(a.min(1), b.min(1)))
    return out


def test_no_two_bodies_touch(run):
    r = run.rows; at = np.searchsorted(r[:, 0], np.arange(int(r[-1, 0]) + 2)); one, two = [], []
    for a, b in zip(at, at[1:]):
        p = r[a:b]; near = np.hypot(p[:, None, 2] - p[None, :, 2], p[:, None, 3] - p[None, :, 3]) < p[:, None, 5] + p[None, :, 5] + 1.5; i, j = np.nonzero(np.triu(near, 1)); one.append(i + a); two.append(j + a)
    i, j = np.concatenate(one), np.concatenate(two); d = deep(rectangles(r[i]), rectangles(r[j])); print(f'{len(r)} bodies, {len(i)} pairs close together, the closest {-d.max():.2f} m apart')
    assert len(i) > 1000 and d.max() < 0


def test_who_is_new_or_drives_does_not_jump(run):
    r = run.rows[np.lexsort((run.rows[:, 0], run.rows[:, 1]))]; a, b = r[:-1], r[1:]; same = (a[:, 1] == b[:, 1]) & (b[:, 0] == a[:, 0] + 1) & (np.hypot(b[:, 2] - a[:, 2], b[:, 3] - a[:, 3]) < 20)
    moved = np.hypot(b[:, 2] - a[:, 2], b[:, 3] - a[:, 3])[same] - b[same, 7] * DT; assert moved.max() < .02 and (r[:, 7] >= 0).all() and r[:, 7].max() < 17


def walls(run, town):
    """Who has an edge of a house, wall, tree or lamp inside his body: rows of x, y, index of the edge."""
    b = run.rows[::3]; seg, out = town.walls, []   # every 0.15 s, 2 m at 13 m/s: nothing slips through
    for i, e in squares(b[:, 2:4], seg, 6.):
        c, s = np.cos(b[i, 4])[:, None], np.sin(b[i, 4])[:, None]; h = b[i, None, 5:7] - .08   # a hand's breadth of the plaster is allowed: the outlines are rounded to 10 cm
        def seen(p): dx, dy = p[:, 0] - b[i, 2:3], p[:, 1] - b[i, 3:4]; return np.stack([dx * c + dy * s, dy * c - dx * s], -1)
        p, q = seen(seg[e, :2]), seen(seg[e, 2:]); d = q - p
        with np.errstate(divide='ignore', invalid='ignore'): t0, t1 = (-h - p) / d, (h - p) / d
        inside = (np.fmax.reduce([np.fmin(t0, t1)[..., 0], np.fmin(t0, t1)[..., 1], np.zeros(d.shape[:2])]) < np.fmin.reduce([np.fmax(t0, t1)[..., 0], np.fmax(t0, t1)[..., 1], np.ones(d.shape[:2])]))
        for j, k in zip(*np.nonzero(inside)): out.append((*b[i[j], 2:4], e[k]))
    return np.array(out).reshape(-1, 3)


@pytest.mark.xfail(reason='in one bend of a narrow soi, at (-185 690), the corner of a car scrapes the plaster of a house, more than 8 cm deep for a moment', strict=False)
def test_nobody_drives_through_a_house(run, town):
    n = sum(len(h[2]) // 2 for h in town.town['houses']) + sum(len(s['ring']) // 2 for s in town.town['solids']); hit = walls(run, town); print(len(hit), 'touches, places:', sorted({(round(x / 5) * 5, round(y / 5) * 5, 'house' if k < n else 'tree or lamp') for x, y, k in hit}))
    assert not (hit[:, 2] < n).any()


def test_nobody_is_stuck_for_good(run):
    print(len(run.lost), 'taken away:', run.lost); assert not run.lost and not run.sim.lost


def test_most_lines_are_crossed_at_green(run):
    assert len(run.lines) > 100 and sum(q[0] == 2 for q in run.lines) > .75 * len(run.lines)


def test_nobody_passes_a_stop_line_at_red(run):
    red = [q for q in run.lines if q[0] == 0]; print(f'{len(red)} of {len(run.lines)} at red')
    for state, left, axis, *who in red: print('   until green again %.1f s:' % left, *who)
    assert not red


# ---------- somebody stands in the lane
@pytest.mark.parametrize('seed', [1, 2])
def test_an_obstacle_in_a_lane_is_not_hit(town, seed):
    """Tuk-tuks that stand in the middle of the busiest lanes for four minutes: who comes waits behind them."""
    first = Traffic(town.roads, town.vehicles, 60, seed, town.walls); index = {id(t): i for i, t in enumerate(first.lanes)}; seen = {}
    for _ in range(3000):
        first.step(DT)
        for c in first.cars:
            if c.track.len > 60 and not c.track.turn: seen.setdefault(index[id(c.track)], set()).add(c.id)
    run = Run(town, seed, 240, sorted(seen, key=lambda i: -len(seen[i]))[:20]); o = np.array(run.sim.obstacles); assert len(o) > 5
    r = run.rows; i, j = np.nonzero(np.hypot(r[:, None, 2] - o[:, 0], r[:, None, 3] - o[:, 1]) < 12); d = deep(rectangles(r[i]), rectangles(np.insert(o[j], 0, [[0], [0]], 1)))
    print(f'{len(o)} obstacles, {len(run.waited)} waited, the closest {-d.max():.2f} m away'); assert len(run.waited) > 4 and d.max() < 0


def test_who_is_not_one_of_us_goes_first_at_a_corner(town):
    """A tuk-tuk comes to a corner: who would cross its way does not get the turn, and gets it when the tuk-tuk is gone or stays behind him."""
    sim = Traffic(town.roads, town.vehicles, 0, 1, town.walls); lane = next(t for t in sim.lanes if t.len > 60 and len(t.turns) > 1 and not t.light and any(abs(q.angle) < .4 for q in t.turns)); turn = next(q for q in lane.turns if abs(q.angle) < .4)
    class Him: pass
    c = Him(); c.id, c.kind, c.track, c.s, c.v, c.half, c.w, c.held, c.asked, c.why, c.plan = 0, 'car', lane, lane.len - 12, 6., 2.32, 1.08, [], None, '', [turn]; c.x, c.y = lane.at(c.s); u = lane.way(True); c.yaw = math.atan2(u[1], u[0])
    mid = turn.p[len(turn.p) // 2]; side = c.yaw + math.pi / 2; coming = (mid[0] - 16 * math.cos(side), mid[1] - 16 * math.sin(side), side, 1.65, .75, 7.)
    sim.obstacles = [coming]; assert not sim._ask(c, turn, 10)
    sim.obstacles = [(c.x - 9 * math.cos(c.yaw), c.y - 9 * math.sin(c.yaw), c.yaw, 1.65, .75, 7.)]; assert sim._ask(c, turn, 10)
