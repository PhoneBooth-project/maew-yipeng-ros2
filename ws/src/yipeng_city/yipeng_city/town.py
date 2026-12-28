"""The town without ROS: reads data/, knows what is solid, how far a beam gets and what time the lights show.
Everything in the ROS frame `map`: x east, y north, z up, metres, radians. tools/make_data.py brought it there."""
import json, math
from functools import cached_property
from pathlib import Path
import numpy as np


def share(package='yipeng_city'):
    from ament_index_python.packages import get_package_share_directory
    return Path(get_package_share_directory(package))


class Town:
    def __init__(self, data=None):
        self.dir = Path(data) if data else share() / 'data'

    def read(self, name): return json.loads((self.dir / name).read_text())
    @cached_property
    def town(self): return self.read('town.json')
    @cached_property
    def roads(self): return self.read('roads.json')
    @cached_property
    def places(self): return {p['id']: p for p in self.read('places.json')['places']}
    @cached_property
    def vehicles(self): return self.read('vehicles.json')
    @cached_property
    def ground(self): return np.load(self.dir / 'ground.npz')

    @cached_property
    def walls(self):
        """Every edge of what stands: (n, 4) x0 y0 x1 y1. Houses, walls, the gate, stalls, trunks, lamp posts."""
        out = [edges(h[2]) for h in self.town['houses']] + [edges(s['ring']) for s in self.town['solids']]
        for list_, r in ((self.town['trees'], .22), (self.town['lamps'], .1)):
            for x, y in list_: out.append(edges([v for k in range(6) for v in (x + r * math.cos(k * math.pi / 3), y + r * math.sin(k * math.pi / 3))]))
        return np.concatenate(out)

    @cached_property
    def shores(self):
        """The edges of the moat and the ponds: the laser does not see them, the tuk-tuk must not cross them."""
        return np.concatenate([edges(r) for r in self.read('water.json')['rings']])


LAT, LON = 18.7883, 98.9859   # the origin of `map`: the middle of the old town
def earth(x, y):
    """A spot of the map as (latitude, longitude), the way the data were made flat (city/tools/citydata.py of the web game)."""
    return LAT + y / 110640, LON + x / (111320 * math.cos(math.radians(LAT)))


def edges(ring):
    p = np.asarray(ring, float).reshape(-1, 2)
    return np.hstack([p, np.roll(p, -1, 0)])


class Near:
    """The edges around somebody who moves: picked anew after some metres, so that every look costs little."""
    def __init__(self, segments, reach=45., again=8.):
        self.all, self.reach, self.again, self.at = segments, reach, again, None
        self.lo, self.hi = np.minimum(segments[:, :2], segments[:, 2:]), np.maximum(segments[:, :2], segments[:, 2:])

    def __call__(self, x, y):
        if self.at is None or math.hypot(x - self.at[0], y - self.at[1]) > self.again:
            r, p = self.reach + self.again, np.array([x, y])
            self.at, self.some = (x, y), self.all[((self.lo < p + r) & (self.hi > p - r)).all(1)]
        return self.some


def into(seg, x, y, yaw):
    """Edges as somebody at (x, y, yaw) sees them: x ahead, y to the left."""
    c, s = math.cos(yaw), math.sin(yaw)
    d = seg.reshape(-1, 2) - (x, y)
    return np.stack([d[:, 0] * c + d[:, 1] * s, d[:, 1] * c - d[:, 0] * s], 1).reshape(-1, 4)


def box_edges(x, y, yaw, long, wide):
    c, s, a, b = math.cos(yaw), math.sin(yaw), long / 2, wide / 2
    return edges([v for u, w in ((a, b), (-a, b), (-a, -b), (a, -b)) for v in (x + u * c - w * s, y + u * s + w * c)])


def scan(seg, angles, far):
    """How far each beam gets from the origin; edges as `into` gives them. inf: nothing within `far`."""
    out = np.full(len(angles), np.inf)
    if not len(seg): return out
    a, d = seg[:, :2], seg[:, 2:] - seg[:, :2]
    u = np.stack([np.cos(angles), np.sin(angles)], 1)
    den = u[:, :1] * d[:, 1] - u[:, 1:] * d[:, 0]
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (a[:, 0] * d[:, 1] - a[:, 1] * d[:, 0]) / den
        k = (a[:, 0] * u[:, 1:] - a[:, 1] * u[:, :1]) / den
    t[~((t > 0) & (k >= 0) & (k <= 1))] = np.inf
    out = t.min(1); out[out > far] = np.inf
    return out


def room(seg, long, wide):
    """Metres between a body (middle at the origin, x ahead) and the nearest edge; 0 when an edge is inside it."""
    if not len(seg): return math.inf
    h = np.array([long / 2, wide / 2])
    a, d = seg[:, :2], seg[:, 2:] - seg[:, :2]
    with np.errstate(divide='ignore', invalid='ignore'):   # Liang and Barsky: is a piece of the edge in the box?
        t0, t1 = (-h - a) / d, (h - a) / d
    still = np.abs(d) < 1e-9; inside = np.abs(a) <= h
    lo = np.where(still, np.where(inside, -np.inf, np.inf), np.minimum(t0, t1)).max(1)
    hi = np.where(still, np.where(inside, np.inf, -np.inf), np.maximum(t0, t1)).min(1)
    if (np.maximum(lo, 0) <= np.minimum(hi, 1)).any(): return 0.
    ends = np.concatenate([a, seg[:, 2:]])
    best = np.linalg.norm(np.maximum(np.abs(ends) - h, 0), axis=1).min()
    for cx in (-h[0], h[0]):   # and the four corners of the body against the edges
        for cy in (-h[1], h[1]):
            c = np.array([cx, cy]); k = np.clip(((c - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
            best = min(best, np.linalg.norm(a + d * k[:, None] - c, axis=1).min())
    return float(best)


# ---------- the traffic lights: a function of the clock and nothing else, the same as in Signals.luau of the Roblox version
GREEN, YELLOW, STILL, WALK = 13., 2.6, 1.6, 7.
def light(time, crossing, axis, both):
    """0 red, 1 yellow, 2 green, and the seconds until that changes."""
    half = GREEN + YELLOW + STILL
    whole = 2 * half if both else half + WALK
    t = (time + crossing * 7.3 + (axis * half if both else 0)) % whole
    if t < GREEN: return 2, GREEN - t
    if t < GREEN + YELLOW: return 1, GREEN + YELLOW - t
    return 0, whole - t
