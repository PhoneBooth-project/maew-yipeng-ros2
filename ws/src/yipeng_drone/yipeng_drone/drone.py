"""The drone, numbers only, no ROS: where it flies and what its LiDAR meets below."""
import math
import numpy as np

HIGH, FAST, PUSH, WIDE = 70., 40., 9., 105.   # metres above the ground, m/s, m/s2, metres from one line to the next
BEAMS, LINES, OPEN = 240, 8, math.radians(54)   # across the way, along it, and how far to each side it looks


class Drone:
    def __init__(self, town, home=(806., -72.)):
        m = np.load(town.dir / 'tops.npz'); self.top, self.origin = m['top'].astype(np.float32) / 4, m['origin']; c = np.load(town.dir / 'map.npz'); self.cells, self.cell0, self.res = c['cells'], c['origin'], float(c['resolution'])
        self.home, self.p, self.v, self.yaw, self.mode, self.rng = np.array([*home, 1.]), np.array([*home, 1.]), np.zeros(3), 0., 'home', np.random.default_rng(4); self.next = 0; h, w = self.top.shape
        x0, y0 = self.origin; xs = np.arange(x0 + w - 45, x0, -WIDE); self.way = [(x, y0 + (30 if up else h - 30)) for i, x in enumerate(xs) for up in ((True, False) if i % 2 else (False, True))]   # from the east, up and down

    def go(self, mode):
        if mode == 'scan' and self.next >= len(self.way): self.next = 0
        self.mode = mode

    def step(self, dt, tuktuk=None):
        if self.mode == 'scan':
            if self.next >= len(self.way): self.mode = 'home'; return
            goal = np.array([*self.way[self.next], HIGH])
            if math.hypot(*(goal - self.p)[:2]) < 12: self.next += 1
        elif self.mode == 'follow' and tuktuk: goal = np.array([tuktuk[0] - 14 * math.cos(tuktuk[2]), tuktuk[1] - 14 * math.sin(tuktuk[2]), 32.])
        else: goal = self.home if math.hypot(*(self.home - self.p)[:2]) < 3 else np.array([*self.home[:2], HIGH])
        d = goal - self.p; l = np.linalg.norm(d); most = min(FAST, math.sqrt(2 * PUSH * .6 * l)); want = d / max(l, 1e-6) * most; a = want - self.v; n = np.linalg.norm(a); self.v += a * min(1, PUSH * dt / max(n, 1e-6)); self.p += self.v * dt
        self.p[2] = max(1., self.p[2])
        if math.hypot(*self.v[:2]) > 1.5: self.yaw += math.remainder(math.atan2(self.v[1], self.v[0]) - self.yaw, 2 * math.pi) * min(1, 3 * dt)

    def surface(self, x, y):
        i, j = (x - self.origin[0]).astype(int), (y - self.origin[1]).astype(int); ok = (i >= 0) & (j >= 0) & (i < self.top.shape[1]) & (j < self.top.shape[0]); out = np.full(x.shape, -np.inf, np.float32); out[ok] = self.top[j[ok], i[ok]]; return out

    def look(self):
        """A brush of beams across the way: points (n, 4) on the map, x y z brightness. Roofs hide what lies behind them; water gives nothing back."""
        if self.p[2] < 8: return np.zeros((0, 4), np.float32)
        side, along = np.meshgrid(np.linspace(-OPEN, OPEN, BEAMS) + self.rng.uniform(-.004, .004, BEAMS), np.linspace(-.09, .09, LINES) + self.rng.uniform(-.01, .01)); s, f = np.tan(side).ravel(), np.tan(along).ravel(); c, n = math.cos(self.yaw), math.sin(self.yaw)
        ux, uy = f * c + s * n, f * n - s * c; z = np.arange(min(64., self.p[2] - 2), -.01, -.5, dtype=np.float32)[:, None]   # down from the highest roof in half metres
        x, y = self.p[0] + ux * (self.p[2] - z), self.p[1] + uy * (self.p[2] - z); hit = self.surface(x, y) >= z; ok = hit.any(0); k = hit.argmax(0)[ok]; i = np.flatnonzero(ok); x, y, z = x[k, i], y[k, i], z[k, 0]
        a, b = ((x - self.cell0[0]) / self.res).astype(int), ((y - self.cell0[1]) / self.res).astype(int); wet = (z < .6) & (self.cells[np.clip(b, 0, self.cells.shape[0] - 1), np.clip(a, 0, self.cells.shape[1] - 1)] == 100); keep = ~wet
        return np.stack([x, y, z + self.rng.normal(0, .04, len(z)), np.where(z > 1, .6, .2)], 1)[keep].astype(np.float32)
