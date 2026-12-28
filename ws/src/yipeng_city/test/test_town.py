"""The town without a ROS graph: are the axes right, is the map right, do scan() and room() tell the truth?
All tests together, below a minute: docker/ros.sh python3 -m pytest -q src/yipeng_city/test src/yipeng_traffic/test src/yipeng_stations/test"""
import math, sys
from collections import deque
from pathlib import Path
import numpy as np, pytest
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))   # the code beside this test, not an older one that is installed
from yipeng_city.town import Near, Town, box_edges, edges, into, room, scan

# city/places.json of the web game, copied by hand: (x, z) of the place, (x, z, yaw) of its kerb. x east, z SOUTH; yaw 0 looks south and grows towards east.
WEB = dict(thaphae=((776.7, 59.5), (761.4, 55.8, 3.06)), changphueak=((73.2, -789.2), (73.1, -775.5, -1.59)), suandokgate=((-812.3, -59.3), (-799.3, -40.9, -.07)),
           chiangmaigate=((324.7, 768.4), (336.9, 754.6, 1.49)), siphum=((806.5, -754.9), (790, -738.1, -2.44)), katam=((717.3, 767.3), (707.9, 755.9, 2.39)),
           kuhueang=((-833.9, 727.3), (-821.2, 716.7, .73)), chaomengrai=((-185.7, 353.4), (-140.9, 375.7, -2.78)), chetlin=((208.9, 497.1), (278.5, 469, -3)),
           wualai=((209.3, 818.1), (210.6, 819.1, -1.19)))


@pytest.fixture(scope='module')
def town(): return Town(ROOT / 'data')


# ---------- axes
@pytest.mark.parametrize('id, east, north', [('thaphae', 1, 0), ('changphueak', 0, 1), ('chiangmaigate', 0, -1), ('suandokgate', -1, 0)])
def test_every_gate_lies_on_its_side(town, id, east, north):
    x, y = town.places[id]['at']
    if east: assert x * east > 700 and abs(y) < 100
    else: assert y * north > 700 and abs(x) < 400


@pytest.mark.parametrize('id', WEB)
def test_a_kerb_looks_the_same_way_on_the_ground(town, id):
    (ax, az), (x, z, yaw) = WEB[id]; p = town.places[id]; kx, ky, r = p['kerb']
    assert p['at'] == pytest.approx([ax, -az], abs=.011) and (kx, ky) == pytest.approx((x, -z), abs=.011)
    ahead = x + 20 * math.sin(yaw), z + 20 * math.cos(yaw)   # 20 m ahead, as the web game goes
    assert (kx + 20 * math.cos(r), ky + 20 * math.sin(r)) == pytest.approx((ahead[0], -ahead[1]), abs=.05)


def segments(town):
    """All pieces of the middle lines of the streets: from, to, half width, one-way."""
    r = town.roads; n = np.array(r['nodes']).reshape(-1, 2); a, b, half, one = [], [], [], []
    for s in r['streets']:
        p = n[s[10:]]; a.append(p[:-1]); b.append(p[1:]); half += [s[4] / 2] * (len(p) - 1); one += [s[2] == 1] * (len(p) - 1)
    return np.concatenate(a), np.concatenate(b), np.array(half), np.array(one)


def test_kerbs_lie_along_their_street_on_its_left_side(town):
    """Independent of the other: the streets came by another way. A yaw or a map that is turned or mirrored would stand across the street, or on the right."""
    a, b, half, one = segments(town); d = b - a; l2 = np.maximum((d * d).sum(1), 1e-9); across, right, wrong = [], [], []
    for id, p in town.places.items():
        if 'kerb' not in p: continue
        x, y, yaw = p['kerb']; q = np.array([x, y]); k = np.clip(((q - a) * d).sum(1) / l2, 0, 1); i = np.hypot(*(a + d * k[:, None] - q).T).argmin()
        way = math.atan2(d[i][1], d[i][0]); off = math.remainder(yaw - way, 2 * math.pi)
        if one[i] and abs(off) > math.pi / 2: wrong.append(id)
        if abs(math.sin(off)) > .3: across.append(id); continue
        m = a[i] + d[i] * k[i]   # from the middle of the street to the kerb: to the left of whoever looks along yaw
        if (y - m[1]) * math.cos(yaw) - (x - m[0]) * math.sin(yaw) < 0 and not one[i]: right.append(id)
    print('across', across, 'right', right, 'against', wrong)
    assert len(across) <= 2 and not right and not wrong


# ---------- the map
def blocked(town):
    m = np.load(town.dir / 'map.npz'); cells, res, org = m['cells'], float(m['resolution']), m['origin']
    def at(p): k = np.floor((np.asarray(p, float) - org) / res).astype(int); return cells[k[..., 1], k[..., 0]]
    return cells, res, org, at


def within(ring, res, org, shape):
    """Rows and columns of the cells that lie in a ring together with their four neighbours (even or odd number of edges to the right of the middle)."""
    e = edges(ring); lo, hi = e[:, :2].min(0), e[:, :2].max(0); a = np.maximum(0, np.floor((lo - org) / res).astype(int)); b = np.minimum(np.array(shape)[::-1], np.ceil((hi - org) / res).astype(int) + 1)
    x, y = org[0] + (np.arange(a[0], b[0]) + .5) * res, org[1] + (np.arange(a[1], b[1]) + .5) * res; odd = np.zeros((len(y), len(x)), bool)
    for x0, y0, x1, y1 in e.tolist():
        if y0 == y1: continue
        rows = (y0 > y) != (y1 > y); odd[rows] ^= x[None] < (x0 + (y[rows] - y0) * (x1 - x0) / (y1 - y0))[:, None]
    core = odd.copy(); core[[0, -1]] = core[:, [0, -1]] = False; core[1:-1, 1:-1] &= odd[2:, 1:-1] & odd[:-2, 1:-1] & odd[1:-1, 2:] & odd[1:-1, :-2]
    j, i = np.nonzero(core); return j + a[1], i + a[0]


def test_map_blocks_houses_walls_and_moat(town):
    cells, res, org, _ = blocked(town); count = 0   # at the rim a cell may go either way
    for ring in [h[2] for h in town.town['houses']] + [s['ring'] for s in town.town['solids']] + town.read('water.json')['rings']:
        j, i = within(ring, res, org, cells.shape); count += len(j)
        assert (cells[j, i] == 100).all(), f'free cells in what stands at {ring[:2]}'
    print(count, 'cells of', (cells == 100).sum(), 'blocked ones looked at'); assert count > .8 * (cells == 100).sum()


def test_map_leaves_the_streets_free(town):
    _, _, _, at = blocked(town); r = town.roads; n = np.array(r['nodes']).reshape(-1, 2); bad = []
    for i, s in enumerate(r['streets']):
        if not s[5] & 4 or s[5] & 1: continue   # those with traffic and without stalls
        for a, b in zip(n[s[10:-1]], n[s[11:]]):
            p = a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)))))[:, None]; p = p[(p > (-984, -964)).all(1) & (p < (999, 984)).all(1)]
            if (at(p) == 100).any(): bad.append((i, r['names'][s[1]], *p[at(p) == 100][0].round(1)))
    assert not bad


def test_a_tuktuk_fits_through_tha_phae_gate(town):
    """From the kerb inside the wall to the square outside, with a metre of air on both sides, and through the arch, not round it."""
    cells, res, org, _ = blocked(town); gate = town.places['thaphae']; lo = np.array([755, -80]); a = ((lo - org) / res).astype(int); size = 100
    wall = cells[a[1]:a[1] + size, a[0]:a[0] + size] == 100; near = wall.copy()
    for dy in range(-2, 3):
        for dx in range(-2, 3): near |= np.roll(wall, (dy, dx), (0, 1))
    here, goal = (tuple(((np.array(gate[k][:2]) - lo) / res).astype(int)) for k in ('kerb', 'door')); came, todo = {here: None}, deque([here])
    while todo and goal not in came:
        x, y = todo.popleft()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= q[0] < size and 0 <= q[1] < size and q not in came and not near[q[1], q[0]]: came[q] = (x, y); todo.append(q)
    assert goal in came; way = [goal]
    while came[way[-1]]: way.append(came[way[-1]])
    p = lo + (np.array(way) + .5) * res; mid = p[np.abs(p[:, 0] - gate['at'][0]) < .6]
    assert len(p) * res < 1.6 * abs(gate['door'][0] - gate['kerb'][0]) and (np.abs(mid[:, 1] - gate['at'][1]) < 4).all()


# ---------- how far a beam gets, how much room a body has
HALL = box_edges(0, 0, 0, 10, 6)


def test_scan_in_a_hall():
    a = np.radians([0, 90, 180, 270, 45]); assert scan(HALL, a, 30) == pytest.approx([5, 3, 5, 3, 3 * math.sqrt(2)])
    assert np.isinf(scan(HALL, a[:1], 4.9)).all() and np.isinf(scan(HALL[:0], a, 30)).all()
    assert scan(into(HALL, 2, 1, math.pi / 2), a[:4], 30) == pytest.approx([2, 7, 4, 3])   # from another spot, looking north
    post = np.array([[7., -1, 7, 1], [3, .5, 3, 2]]); assert scan(post, np.array([0.]), 30) == pytest.approx([7])   # past the end of the nearer one


def test_room_in_a_hall():
    assert room(HALL, 4, 2) == pytest.approx(2) and room(into(HALL, 2.5, 0, 0), 4, 2) == pytest.approx(.5)
    assert room(into(HALL, 0, 0, math.pi / 2), 4, 2) == pytest.approx(1)          # across the hall
    assert room(HALL[:0], 4, 2) == math.inf and room(np.array([[-9., 0, 9, 0]]), 4, 2) == 0 and room(np.array([[.1, .1, .2, .1]]), 4, 2) == 0
    assert room(np.array([[5., 5, 9, 9]]), 4, 2) == pytest.approx(5)              # corner against the end of an edge: 3, 4, 5
    assert room(np.array([[0., 5, 5, 0]]), 4, 2) == pytest.approx(math.sqrt(2))   # corner (2, 1) against the middle of an edge, x + y = 5
    assert room(np.array([[2., -3, 2, 3]]), 4, 2) == 0 and room(np.array([[2.01, -3, 2.01, 3]]), 4, 2) == pytest.approx(.01)


def test_scan_against_one_by_one():
    rng = np.random.default_rng(14)
    for _ in range(12):
        seg = rng.uniform(-20, 20, (15, 4)); angles = rng.uniform(-math.pi, math.pi, 40); far = rng.uniform(8, 40); want = []
        for a in angles:
            best = math.inf
            for x0, y0, x1, y1 in seg:
                t, k = np.linalg.solve([[math.cos(a), x0 - x1], [math.sin(a), y0 - y1]], [x0, y0])
                if t > 0 and 0 <= k <= 1 and t <= far: best = min(best, t)
            want.append(best)
        assert scan(seg, angles, far) == pytest.approx(want, rel=1e-6)


def test_room_against_thousands_of_points():
    rng = np.random.default_rng(7); k = np.linspace(0, 1, 4001)[:, None, None]; hit = 0
    for _ in range(250):
        c = rng.uniform(-9, 9, (6, 2)); seg = np.hstack([c, c + rng.normal(0, 3, (6, 2))]); long, wide = rng.uniform(1.5, 9), rng.uniform(.7, 2.6)
        p = seg[:, :2] + (seg[:, 2:] - seg[:, :2]) * k; slow = np.hypot(*np.maximum(np.abs(p) - (long / 2, wide / 2), 0).reshape(-1, 2).T).min(); hit += slow == 0
        assert room(seg, long, wide) == pytest.approx(slow, abs=.006)
    assert 40 < hit < 210


def test_the_edges_around_somebody_are_enough(town):
    """Near leaves most edges out: whoever moves must not see less because of that."""
    near = Near(town.walls); rng = np.random.default_rng(3); angles = np.linspace(-math.pi, math.pi, 90)
    for id in ('thaphae', 'threekings', 'chiangmaigate'):
        x, y, yaw = town.places[id]['kerb']
        for _ in range(12):
            some = near(x, y); assert len(some) < 6000
            assert (scan(into(some, x, y, yaw), angles, 40) == scan(into(town.walls, x, y, yaw), angles, 40)).all()
            assert room(into(some, x, y, yaw), 3.3, 1.5) == room(into(town.walls, x, y, yaw), 3.3, 1.5)
            x += rng.normal(0, 4); y += rng.normal(0, 4); yaw += rng.normal(0, .5)
