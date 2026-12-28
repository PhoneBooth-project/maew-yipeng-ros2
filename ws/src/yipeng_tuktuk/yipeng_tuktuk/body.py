"""The body of ยายสาย's tuk-tuk, numbers only, no ROS: how it gathers speed, steers, what it runs into, what its scanner sees.
Speeds and grip are those of the web game (game/wheel.js, HANDLING.tuktuk). Three wheels, one of them in front that steers: it cannot turn on the spot.
base_link: on the ground in the middle of the body, x ahead, y left."""
import math
import numpy as np
from yipeng_city.town import Near, box_edges, into, room, scan

LONG, WIDE, HIGH = 3.3, 1.5, 2.03
AXLE, BASE = .88, 2.08            # the rear axle lies this far behind the middle; metres between the axles
TOP, PUSH, STOP, LOCK = 17., 5.2, 9.5, .7   # m/s, m/s2, m/s2, radians of the front wheel
BACK = 3.                         # m/s backwards at most
SCAN_N, SCAN_WIDE, SCAN_FAR, SCAN_X, SCAN_Z = 361, math.radians(270), 30., 1.62, .55   # the scanner sits on the nose


class Body:
    def __init__(self, town, x, y, yaw, seed=1):
        self.walls, self.shores = Near(town.walls), Near(town.shores)
        self.x, self.y, self.yaw, self.v, self.w, self.steer = x, y, yaw, 0., 0., 0.
        self.contacts, self.touching, self.what, self.way = 0, False, '', 0.
        self.others, self.rng = [], np.random.default_rng(seed)   # others: (x, y, yaw, long, wide)
        self.angles = np.linspace(-SCAN_WIDE / 2, SCAN_WIDE / 2, SCAN_N)

    def _solid(self):
        near = [o for o in self.others if math.hypot(o[0] - self.x, o[1] - self.y) < 45]
        return np.concatenate([self.walls(self.x, self.y), *(box_edges(*o) for o in near)]) if near else self.walls(self.x, self.y)

    def _hits(self, x, y, yaw):
        """What the body would touch if it stood there."""
        if room(into(self.walls(x, y), x, y, yaw), LONG, WIDE) == 0: return 'wall'
        if room(into(self.shores(x, y), x, y, yaw), LONG, WIDE) == 0: return 'water'
        for o in self.others:
            if math.hypot(o[0] - x, o[1] - y) < 9 and touch((x, y, yaw, LONG, WIDE), o): return 'vehicle'
        return ''

    def step(self, dt, v, w):
        """dt seconds with the wish v (m/s ahead) and w (rad/s to the left)."""
        n = max(1, math.ceil(dt * max(50, abs(self.v) * 10)))
        for _ in range(n): self._step(dt / n, v, w)

    def _step(self, dt, v, w):
        v = max(-BACK, min(TOP, v)); d = v - self.v
        slower = abs(v) < abs(self.v) or v * self.v < 0
        most = STOP if slower else PUSH * max(.05, 1 - (self.v / TOP) ** 2)
        self.v += max(-most * dt, min(most * dt, d))
        aim = math.atan(BASE * w / v) if abs(v) > .05 else math.copysign(LOCK, w) if w else 0.
        self.steer += (max(-LOCK, min(LOCK, aim)) - self.steer) * (1 - math.exp(-dt * 9))
        if abs(self.v) < 1e-3: self.v = 0. if v == 0 else self.v
        self.w = self.v * math.tan(self.steer) / BASE
        if self.v == 0: return
        x, y, yaw = self._after(dt); hit = self._hits(x, y, yaw)
        if hit and not (hit == 'vehicle' and self._hits(self.x, self.y, self.yaw) == 'vehicle' and self._leaves(x, y)):
            if not self.touching: self.contacts += 1; self.what = hit
            lo, hi = 0., dt   # up to the wall and no further: there it stands free and can go the other way
            for _ in range(7):
                mid = (lo + hi) / 2
                if self._hits(*self._after(mid)): hi = mid
                else: lo = mid
            if not self._hits(*self._after(lo)): self.x, self.y, self.yaw = self._after(lo)
            self.touching = True; self.v = self.w = 0.; return
        self.way += math.hypot(x - self.x, y - self.y); self.x, self.y, self.yaw = x, y, yaw
        if self.touching and not hit and self.clearance() > .05: self.touching = False   # free again: the next touch is a new one

    def _after(self, dt):
        """Where it stands dt seconds later if nothing is in the way: the rear axle rolls, the rest follows."""
        rx, ry = self.x - AXLE * math.cos(self.yaw), self.y - AXLE * math.sin(self.yaw); half = self.yaw + self.w * dt / 2; yaw = math.remainder(self.yaw + self.w * dt, 2 * math.pi)
        return rx + self.v * dt * math.cos(half) + AXLE * math.cos(yaw), ry + self.v * dt * math.sin(half) + AXLE * math.sin(yaw), yaw

    def _leaves(self, x, y):
        o = min(self.others, key=lambda o: math.hypot(o[0] - self.x, o[1] - self.y)); return math.hypot(o[0] - x, o[1] - y) > math.hypot(o[0] - self.x, o[1] - self.y)

    def clearance(self):
        return room(into(self._solid(), self.x, self.y, self.yaw), LONG, WIDE)

    def scan(self):
        """Metres along each of the beams, inf where nothing is; about 1 cm of noise."""
        x, y = self.x + SCAN_X * math.cos(self.yaw), self.y + SCAN_X * math.sin(self.yaw)
        r = scan(into(self._solid(), x, y, self.yaw), self.angles, SCAN_FAR)
        return np.where(np.isfinite(r), np.maximum(.05, r + self.rng.normal(0, .01, SCAN_N)), r)


def touch(a, b):
    """Do two boxes (x, y, yaw, long, wide) overlap?"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    for yaw in (a[2], a[2] + math.pi / 2, b[2], b[2] + math.pi / 2):
        ux, uy = math.cos(yaw), math.sin(yaw)
        if abs(dx * ux + dy * uy) >= sum(abs(math.cos(q[2] - yaw)) * q[3] / 2 + abs(math.sin(q[2] - yaw)) * q[4] / 2 for q in (a, b)): return False
    return True
