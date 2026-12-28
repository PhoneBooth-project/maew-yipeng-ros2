"""A 3D LiDAR on the roof of the tuk-tuk, numbers only, no ROS: 32 rings all around, eight times a second. Houses, walls and trees stand up from the ground
with their true heights, so a beam that goes over a low wall meets the house behind it. Water gives nothing back."""
import math
import numpy as np
from yipeng_city.town import box_edges, edges, into

RINGS, TURN, FAR = 32, 512, 70.
UP = np.radians(np.concatenate([np.linspace(-24, -3, 14), np.linspace(-2, 16, 18)]))   # dense where the town is, as real ones are
MAST = (.62, 2.12)   # metres ahead of the middle, metres above the ground
HOUSE, WALL, TREE, LAMP, CAR, GROUND = .45, .62, .25, .9, .8, {0: .1, 10: .16, 30: .3, 60: .36}   # how brightly things shine back


class Lidar:
    def __init__(self, town, seed=1):
        seg, low, high, glow = [], [], [], []
        def add(e, a, b, g): seg.append(e); low.append(np.full(len(e), a)); high.append(np.full(len(e), b)); glow.append(np.full(len(e), g))
        ring6 = lambda x, y, r: edges([v for k in range(6) for v in (x + r * math.cos(k * math.pi / 3), y + r * math.sin(k * math.pi / 3))])
        for h, _, ring in town.town['houses']: add(edges(ring), 0., h, HOUSE)
        for s in town.town['solids']: add(edges(s['ring']), 0., s['top'], WALL)
        for x, y in town.town['trees']: add(ring6(x, y, .22), 0., 3.6, TREE); add(ring6(x, y, 2.), 3.4, 7.6, TREE)
        for x, y in town.town['lamps']: add(ring6(x, y, .1), 0., 5.1, LAMP)
        self.seg, self.low, self.high, self.glow = map(np.concatenate, (seg, low, high, glow)); self.at = None
        self.a, self.b = np.minimum(self.seg[:, :2], self.seg[:, 2:]), np.maximum(self.seg[:, :2], self.seg[:, 2:])
        m = np.load(town.dir / 'map.npz'); self.cells, self.res, self.origin = m['cells'], float(m['resolution']), m['origin']
        self.water = town.shores is not None; self.rng = np.random.default_rng(seed); self.step = 2 * math.pi / TURN; self.tan = np.tan(UP)

    def _near(self, x, y):
        if self.at is None or math.hypot(x - self.at[0], y - self.at[1]) > 10:
            p = np.array([x, y]); self.at, self.some = (x, y), np.flatnonzero(((self.a < p + FAR + 10) & (self.b > p - FAR - 10)).all(1))
        return self.some

    def look(self, x, y, yaw, others=()):
        """One turn from where the middle of the tuk-tuk is (x, y, yaw); others: (x, y, yaw, long, wide, high). Gives points (n, 4) in the frame of the LiDAR:
        x ahead, y left, z up, brightness; and which of them belong to things that stand still."""
        ox, oy, h0 = x + MAST[0] * math.cos(yaw), y + MAST[0] * math.sin(yaw), MAST[1]; k = self._near(ox, oy); near = [o for o in others if math.hypot(o[0] - x, o[1] - y) < FAR]
        seg = np.concatenate([self.seg[k], *(box_edges(*o[:5]) for o in near)]); n = len(k); m = 4 * len(near)
        low, high, glow = np.concatenate([self.low[k], np.full(m, .12)]), np.concatenate([self.high[k], np.repeat([o[5] for o in near], 4)]), np.concatenate([self.glow[k], np.full(m, CAR)])
        s = into(seg, ox, oy, yaw); p, e = s[:, :2], s[:, 2:] - s[:, :2]; a0, a1 = np.arctan2(s[:, 1], s[:, 0]), np.arctan2(s[:, 3], s[:, 2]); d = np.remainder(a1 - a0 + math.pi, 2 * math.pi) - math.pi
        begin = np.where(d < 0, a1, a0) + math.pi; i0 = np.ceil(begin / self.step).astype(int); count = np.maximum(0, np.floor((begin + np.abs(d)) / self.step).astype(int) - i0 + 1)
        who = np.repeat(np.arange(len(s)), count); turn = (i0[who] + np.arange(len(who)) - np.repeat(np.cumsum(count) - count, count)) % TURN; a = turn * self.step - math.pi; u, v = np.cos(a), np.sin(a)
        with np.errstate(divide='ignore', invalid='ignore'): t = (p[who, 0] * e[who, 1] - p[who, 1] * e[who, 0]) / (u * e[who, 1] - v * e[who, 0])
        ok = np.isfinite(t) & (t > .5) & (t < FAR); t, who, turn = t[ok], who[ok], turn[ok]; far_first = np.argsort(-t); t, who, turn = t[far_first], who[far_first], turn[far_first]
        out, thing = np.full((RINGS, TURN), np.inf), np.full((RINGS, TURN), -2)
        for j in range(RINGS):   # far things first, so that the nearest has the last word
            z = h0 + t * self.tan[j]; q = (z >= low[who]) & (z <= high[who]); out[j, turn[q]] = t[q]; thing[j, turn[q]] = who[q]
            if self.tan[j] < 0 and (g := -h0 / self.tan[j]) < FAR: r = out[j] > g; out[j, r] = g; thing[j, r] = -1
        j, i = np.nonzero(np.isfinite(out)); t, w = out[j, i], thing[j, i]; a = i * self.step - math.pi; c, s_ = math.cos(yaw), math.sin(yaw); u, v = np.cos(a), np.sin(a)
        shine = np.where(w >= 0, glow[np.maximum(w, 0)], 0.); g = w == -1
        gx, gy = ox + t[g] * (u[g] * c - v[g] * s_), oy + t[g] * (u[g] * s_ + v[g] * c); ci, cj = ((gx - self.origin[0]) / self.res).astype(int), ((gy - self.origin[1]) / self.res).astype(int)
        inside = (ci >= 0) & (cj >= 0) & (ci < self.cells.shape[1]) & (cj < self.cells.shape[0]); cell = np.full(len(gx), 60); cell[inside] = self.cells[cj[inside], ci[inside]]
        shine[g] = np.select([cell == k for k in GROUND], list(GROUND.values()), 0.); keep = shine > 0   # 100 on the map and nothing stands there: water
        t = (t * (1 + self.rng.normal(0, .02, len(t)) / np.maximum(t, 1)))[keep]; u, v, j, w = u[keep], v[keep], j[keep], w[keep]
        return np.stack([t * u, t * v, t * self.tan[j], np.clip(shine[keep] + self.rng.normal(0, .03, len(t)), .02, 1)], 1).astype(np.float32), w < n


class Memory:
    """What the LiDAR has seen so far, thinned out: one point for every little cube. That is the map it draws of the town."""
    def __init__(self, cube=.35, most=160000): self.cube, self.most, self.keys, self.points, self.wait = cube, most, np.zeros(0, np.int64), np.zeros((0, 4), np.float32), []
    def add(self, points): self.wait.append(points)
    def merge(self):
        """Takes in what has come since the last time; True when there was something new."""
        if not self.wait or len(self.keys) >= self.most: self.wait = []; return False
        p = np.concatenate(self.wait); self.wait = []; q = np.floor(p[:, :3] / self.cube).astype(np.int64) + (1 << 15, 1 << 15, 1 << 9); key = q[:, 0] << 32 | q[:, 1] << 12 | q[:, 2]
        key, first = np.unique(key, return_index=True); new = ~np.isin(key, self.keys, assume_unique=True)
        self.keys, self.points = np.concatenate([self.keys, key[new]])[:self.most], np.concatenate([self.points, p[first[new]]])[:self.most]; return bool(new.any())
