"""The lanes of the traffic, without a ROS graph: on the left, the right way round, and with room for a car. `pytest -rP` prints the narrowest places."""
import math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np, pytest
SRC = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(SRC / 'yipeng_city'), str(SRC / 'yipeng_traffic')]   # the code beside this test
from yipeng_city.town import Town
from yipeng_traffic.sim import Traffic

HALF = 2.16 / 2   # half a car, or half a red songthaew


@pytest.fixture(scope='module')
def town(): return Town(SRC / 'yipeng_city/data')
@pytest.fixture(scope='module')
def sim(town): return Traffic(town.roads, town.vehicles, 0, walls=town.walls)


def beside(line, p):
    """For points p near a line: how far along it they are, and how far to its left."""
    a, d = line[:-1], np.diff(line, axis=0); l = np.maximum(np.hypot(*d.T), 1e-9); q = p[:, None] - a; k = np.clip((q * d).sum(2) / l ** 2, 0, 1)
    v = q - d * k[..., None]; i = np.hypot(v[..., 0], v[..., 1]).argmin(1); n = np.arange(len(p)); v, u = v[n, i], d[i] / l[i, None]
    return (np.cumsum(l) - l)[i] + k[n, i] * l[i], u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]


def middle(sim, t):
    """The middle line of the street of a lane, in the direction in which the lane goes."""
    return sim.nodes[sim.streets[t.street]['nodes']][::1 if t.forward else -1]


# ---------- which side, which way
def test_on_two_way_streets_one_drives_on_the_left(sim):
    seen = 0
    for t in sim.lanes:
        s = sim.streets[t.street]
        if s['one']: continue
        off = beside(middle(sim, t), t.p)[1]; seen += 1; assert np.median(off) == pytest.approx(s['left'] - s['pitch'] * (t.lane - 1), abs=.25) and np.median(off) > .5, (t.street, s['name'])
        assert (off > .3).mean() > .9 and off.min() > -.5, (t.street, s['name'], off.min().round(2), t.p[off.argmin()].round(1))   # where the middle line has a sharp bend a lane may cut it
    assert seen > 400


def test_lanes_of_one_way_streets_go_only_the_one_way(sim):
    ways = defaultdict(set)
    for t in sim.lanes: ways[t.street].add(t.forward)
    for i, f in ways.items(): assert f == ({True} if sim.streets[i]['one'] else {True, False}) or sim.roads['streets'][i][5] & 48, sim.streets[i]['name']
    for t in sim.lanes:   # and the points of a lane run along the points of its street
        along = beside(middle(sim, t), t.p)[0]; assert along[-1] - along[0] > .8 * t.len - 3, (t.street, t.p[0], t.p[-1])
        for q in t.turns: assert q.to.forward or not sim.streets[q.to.street]['one']


@pytest.mark.parametrize('name, way', {'ถนนศรีภูมิ': (-1, 0), 'ถนนมูลเมือง': (0, 1), 'ถนนบำรุงบุรี': (1, 0), 'ถนนอารักษ์': (0, -1),                               # inside the moat: against the clock
                                       'ถนนมณีนพรัตน์': (1, 0), 'ถนนชัยภูมิ': (0, -1), 'ถนนคชสาร': (0, -1), 'ถนนช่างหล่อ': (-1, 0), 'ถนนบุญเรืองฤทธิ์': (0, 1)}.items())   # outside: with it
def test_round_the_moat_as_in_chiang_mai(sim, name, way):
    """Everybody who has driven there knows it. A mirrored town would go the other way round."""
    lanes = [t for t in sim.lanes if sim.streets[t.street]['name'] == name]; assert len(lanes) > 10 and all(sim.streets[t.street]['one'] for t in lanes)
    d = sum(t.p[-1] - t.p[0] for t in lanes); assert d @ way > .97 * np.hypot(*d) and np.hypot(*d) > 1000


# ---------- how much room there is
def squares(p, seg, reach, size=24.):
    """Points and the edges near them, square by square: nobody has to look at all pairs."""
    lo, hi = np.minimum(seg[:, :2], seg[:, 2:]), np.maximum(seg[:, :2], seg[:, 2:]); u, inv = np.unique(np.floor(p / size), axis=0, return_inverse=True)
    inv = inv.reshape(-1); order = np.argsort(inv, kind='stable'); ends = np.searchsorted(inv[order], np.arange(len(u) + 1))
    for i, c in enumerate(u):
        e = np.flatnonzero(((lo < (c + 1) * size + reach) & (hi > c * size - reach)).all(1))
        if len(e): yield order[ends[i]:ends[i + 1]], e


def nearest(p, seg, reach=6.):
    far, who = np.full(len(p), np.inf), np.full(len(p), -1)
    for i, e in squares(p, seg, reach):
        a, d = seg[e, :2], seg[e, 2:] - seg[e, :2]; q = p[i][:, None] - a; k = np.clip((q * d).sum(2) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
        v = q - d * k[..., None]; r = np.hypot(v[..., 0], v[..., 1]); j = r.argmin(1); far[i], who[i] = r[np.arange(len(i)), j], e[j]
    return far, who


@pytest.fixture(scope='module')
def narrow(town, sim):
    """[(room, kind of obstacle, x, y, street, name)], the narrowest first, one for every lane and turn that has less than 10 cm beside a car of 2.16 m."""
    d = town.town; kinds = np.array(['house'] * sum(len(h[2]) // 2 for h in d['houses']) + ['wall'] * sum(len(s['ring']) // 2 for s in d['solids']) + ['tree'] * 6 * len(d['trees']) + ['lamp'] * 6 * len(d['lamps']))
    assert len(kinds) == len(town.walls); out = {}
    for what, tracks in dict(lane=sim.lanes, turn=[q for t in sim.lanes for q in t.turns]).items():
        p = np.concatenate([t.p for t in tracks]); own = np.repeat(np.arange(len(tracks)), [len(t.p) for t in tracks]); far, who = nearest(p, town.walls); worst = {}
        for i in np.flatnonzero(far < HALF + .1):
            k = own[i], kinds[who[i]]
            if far[i] - HALF < worst.get(k, (9,))[0]: s = tracks[own[i]].street; worst[k] = (round(far[i] - HALF, 2), str(kinds[who[i]]), *p[i].round(1).tolist(), s, sim.streets[s]['name'])
        out[what] = sorted(worst.values()); m = far[np.isfinite(far)] - HALF
        print(f'{what}: {len(tracks)}, {len(p) / 1000:.1f} km looked at; beside a car of 2.16 m there is less than 0 m on {(far < HALF).sum()} m, less than 0.3 m on {(far < HALF + .3).sum()} m, less than 1 m on {(far < HALF + 1).sum()} m')
        for w in out[what][:12]: print('   room %5.2f m, %s at (%.1f %.1f), street %d %s' % w)
    return out


def test_no_lane_runs_through_a_house(narrow):
    """A hand's breadth of the plaster is allowed: the outlines are rounded to 10 cm."""
    assert not [w for w in narrow['lane'] if w[1] in ('house', 'wall') and w[0] < -.1]


def test_no_turn_runs_through_a_house(narrow):
    assert not [w for w in narrow['turn'] if w[1] in ('house', 'wall') and w[0] < -.1]


def test_no_lamp_or_tree_stands_in_the_way(narrow):
    assert not [w for w in narrow['lane'] + narrow['turn'] if w[1] in ('lamp', 'tree') and w[0] < -.05]


def test_who_turns_over_a_lane_of_others_knows_it(sim):
    """Where a turn leads over a lane that is not its own, closer than half a car and half a motorbike, its driver looks at those who drive or wait there, and they look at him."""
    lo, hi = (np.array([f(t.p, axis=0) for t in sim.lanes]) for f in (np.min, np.max)); out = {}
    for t in (t for a in sim.lanes for t in a.turns):
        for i in np.flatnonzero(((lo < t.p.max(0) + 2) & (hi > t.p.min(0) - 2)).all(1)):
            b = sim.lanes[i]
            if b in t.src.sisters or b in t.to.sisters: continue
            far = np.hypot(*(t.p[:, None] - b.p).transpose(2, 0, 1)); m = far.min()
            if m < HALF + .37 and not (any(l is b for l, _, _ in t.over) and t in b.under): out[t.src.street, t.to.street, b.street] = round(float(m), 2), *t.p[np.unravel_index(far.argmin(), far.shape)[0]].round(1).tolist()
    for k, v in sorted(out.items(), key=lambda q: q[1]): print('from street %d to %d over a lane of %d:' % k, '%.2f m apart at (%.1f %.1f)' % v)
    assert not out


def test_the_lanes_are_free_on_the_map(town, sim):
    m = np.load(town.dir / 'map.npz'); cells, res, org = m['cells'], float(m['resolution']), m['origin']; p = np.concatenate([t.p for t in sim.lanes]); k = np.floor((p - org) / res).astype(int)
    k = k[((k >= 0) & (k < cells.shape[::-1])).all(1)]; assert len(k) > .97 * len(p) and (cells[k[:, 1], k[:, 0]] < 100).all()   # some lead out of the map
