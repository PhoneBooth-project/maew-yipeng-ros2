"""Where somebody is now who was seen some fifteen times a second.

A frame of the server says where a player was up to 1/15 s before, and a rider always says speed 0. So place and speed come from the line through
the last half second. Its slope is the middle one of the slopes of all pairs: one frame that came late or not at all changes nothing."""
import math
from statistics import median

LONG, QUIET, JUMP = .5, .25, 12.   # seconds that count, seconds without news after which somebody stands, metres nobody drives between two frames


def line(t, v, now):
    """(slope, value at `now`) of the line through the points."""
    n = len(t); s = median((v[j] - v[i]) / (t[j] - t[i]) for i in range(n) for j in range(i + 1, n))
    return s, median(b + s * (now - a) for a, b in zip(t, v))


class Trail:
    def __init__(self): self.p = []   # (t, x, y, z, yaw without a seam, way driven so far; backwards counts less)

    def add(self, t, x, y, z, yaw):
        way = 0.
        if self.p:
            t0, x0, y0, z0, yaw0, way = self.p[-1]
            if t <= t0: return
            if math.dist((x, y, z), (x0, y0, z0)) > JUMP: self.p.clear()
            else:
                yaw = yaw0 + math.remainder(yaw - yaw0, 2 * math.pi); h = (yaw + yaw0) / 2; way += (x - x0) * math.cos(h) + (y - y0) * math.sin(h)
                if t - t0 > QUIET: self.p = [(t - 1 / 15, *self.p[-1][1:])]   # no news: it stood there until now
        self.p = [q for q in self.p if q[0] > t - LONG] + [(t, x, y, z, yaw, way)]

    def at(self, now):
        """x, y, z, yaw and speed (negative: backwards) at the time `now`."""
        last, x, y, z, yaw, way = self.p[-1]
        if len(self.p) < 2 or now - last > QUIET: return x, y, z, yaw, 0.
        t = [q[0] for q in self.p]; speed, s = line(t, [q[5] for q in self.p], now); _, to = line(t, [q[4] for q in self.p], now); h = (yaw + to) / 2
        return x + (s - way) * math.cos(h), y + (s - way) * math.sin(h), z, to, speed
