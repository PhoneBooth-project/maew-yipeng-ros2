"""The driver: follows a Way with pure pursuit and decides every tenth of a second how fast. Numbers only, no ROS.
It stops at red, lets those go first whose way it would cross, keeps its distance, and brakes for whatever the laser sees and nobody has announced."""
import math
import numpy as np
from yipeng_city.town import box_edges
from yipeng_tuktuk.body import AXLE, LONG, WIDE

NOSE = AXLE + LONG / 2          # from the rear axle to the bumper
SOFT, FIRM, GATHER = 1.7, 3.2, 1.9   # m/s2: how it likes to brake, what it can ask for, how it gathers speed
LOOK = 4.                       # seconds ahead it looks at those who come from the side


def boxes(cx, cy, cyaw, o, long, wide):
    """Which of my bodies (middles cx, cy, headings cyaw, long x wide) overlap the box o = (x, y, yaw, long, wide)? Separating axes, all at once."""
    dx, dy = o[0] - cx, o[1] - cy; ca, sa = np.cos(cyaw), np.sin(cyaw); cb, sb = math.cos(o[2]), math.sin(o[2]); c, s = np.abs(ca * cb + sa * sb), np.abs(sa * cb - ca * sb)
    a, b, p, q = long / 2, wide / 2, o[3] / 2, o[4] / 2
    return (np.abs(dx * ca + dy * sa) < a + p * c + q * s) & (np.abs(dy * ca - dx * sa) < b + p * s + q * c) & (np.abs(dx * cb + dy * sb) < p + a * c + b * s) & (np.abs(dy * cb - dx * sb) < q + a * s + b * c)


class Driver:
    def __init__(self, way, flow=lambda x, y: None):
        """flow(x, y): which way the traffic goes there (Planner.heading), or None: others are expected to follow their lane round a bend."""
        self.flow = flow
        self.way, self.i, self.piece, self.state, self.v, self.waited, self.stuck, self.off, self.s, self.patience = way, 0, 0, 'driving', 0., 0., 0., 0., 0., 30.
        self.cx, self.cy = way.p[:, 0] + AXLE * np.cos(way.yaw), way.p[:, 1] + AXLE * np.sin(way.yaw); self.blocker = None

    @property
    def left(self): return max(0., self.way.length - float(self.way.s[self.i]))

    def step(self, dt, me, v, others=(), lights=None, seen=None):
        """me (x, y, yaw) of the middle, v now; others [(x, y, yaw, long, wide, speed)]; lights(crossing, axis, both) -> (0 red 1 yellow 2 green, seconds);
        seen: (n, 2) what the laser hit, on the map. Gives (m/s, rad/s) and sets state: driving, light, giving way, behind, blocked, lost, arrived."""
        w = self.way; x, y, yaw = me; rx, ry = x - AXLE * math.cos(yaw), y - AXLE * math.sin(yaw); a, b = w.pieces[self.piece]
        lo, hi = max(a, self.i - 3), min(b, self.i + 24); d = np.hypot(w.p[lo:hi + 1, 0] - rx, w.p[lo:hi + 1, 1] - ry); self.i = i = lo + int(d.argmin()); self.off = float(d.min())
        if self.off > 2.2: self.state = 'lost'; self.v = 0.; return 0., 0.
        way = int(w.dir[min(b, a + 1)]); self.s = float(w.s[i]) + way * (math.cos(w.yaw[i]) * (rx - w.p[i][0]) + math.sin(w.yaw[i]) * (ry - w.p[i][1])); rest = float(w.s[b]) - self.s   # metres along the way, exactly
        if rest < .12 or rest < .6 and abs(v) < .03 and self.v < .05:
            if self.piece == len(w.pieces) - 1: self.state = 'arrived'; self.v = 0.; return 0., 0.
            if abs(v) < .1: self.piece += 1; self.i = b; return 0., 0.
            return 0., 0.
        top = max(float(w.top[min(b, i + 1)]), .45); why = 'driving'
        if way > 0: top, why = self._slow(i, b, top, v, me, others, lights, seen)
        else:   # backwards it only looks whether somebody stands there
            j = min(b, i + 7) + 1; near = [o for o in others if math.hypot(o[0] - x, o[1] - y) < 12]
            if any(boxes(self.cx[i + 1:j], self.cy[i + 1:j], w.yaw[i + 1:j], (*o[:3], o[3] + max(0., o[5]) * 1.5, o[4]), LONG + .4, WIDE + .3).any() for o in near if (o[0] - x) * math.cos(yaw) + (o[1] - y) * math.sin(yaw) < 0): top, why, self.v = 0., 'giving way', 0.
        # speed, then the wheel
        speed = min(top, self.v + GATHER * dt, abs(v) + 1.5); self.v = max(0., speed)
        L = min(6., max(1.7, 1.5 + .42 * abs(v))); j = int(np.searchsorted(w.s, w.s[i] + L)); more = 0.
        if j > b: more = float(w.s[i] + L - w.s[b]); j = b
        tx, ty = w.p[j][0] + more * way * math.cos(w.yaw[j]) - rx, w.p[j][1] + more * way * math.sin(w.yaw[j]) - ry
        ahead, side = tx * math.cos(yaw) + ty * math.sin(yaw), ty * math.cos(yaw) - tx * math.sin(yaw); bend = 2 * side / max(.5, ahead * ahead + side * side); bend = max(-.4, min(.4, bend))
        self.waited = self.waited + dt if abs(v) < .2 and why == 'giving way' else max(0., self.waited - 3 * dt)
        self.stuck = self.stuck + dt if abs(v) < .1 and self.v < .2 and why in ('blocked', 'behind') else 0.
        cross = self.blocker is not None and len(self.blocker) == 6 and abs(math.cos(self.blocker[2] - yaw)) < .8; self.patience = 6. if why == 'blocked' or cross else 30.   # a queue takes its time; two who wait for each other do not get on
        self.state = why; return way * self.v, way * self.v * bend

    def _slow(self, i, b, top, v, me, others, lights, seen):
        w = self.way; why = 'driving'; self.blocker = None
        def hold(gap, u, name, who=None):
            """No faster than lets it stop `gap` metres on, behind somebody who goes on with u."""
            nonlocal top, why
            can = math.sqrt(u * u + 2 * SOFT * gap) if gap > 0 else 0.
            if can < top: top, why, self.blocker = can, name, who
        for s, key in w.stops:
            d = s - self.s - NOSE
            if d < -.9 or d > 45 or lights is None: continue
            state, left = lights(*key)
            if state == 0 or state == 1 and d > v * v / (2 * FIRM) - .3: hold(max(0., d - .25), 0., 'light')
        far = v * v / (2 * SOFT) + 12; j1 = min(b, i + int(far * 2) + 1); j1 = max(j1, i + 1); k = slice(i, j1 + 1); cx, cy, cyaw, s = self.cx[k], self.cy[k], w.yaw[k], w.s[k] - w.s[i]
        c0, s0 = math.cos(me[2]), math.sin(me[2]); boxes_near = []
        for o in others:
            dx, dy = o[0] - me[0], o[1] - me[1]; dist = math.hypot(dx, dy)
            if dist > 62: continue
            boxes_near.append(o); ahead = dx * c0 + dy * s0; along = math.cos(o[2] - me[2])
            if dist < far + 8:
                more = .5 if o[5] > .3 else .2; hit = boxes(cx, cy, cyaw, o, LONG + more, WIDE + more)   # past somebody who stands still one may go closely
                if hit.any():
                    j = int(hit.argmax())
                    if j > 0 or ahead > .4: hold(float(s[j]) - .8, max(0., o[5] * math.cos(o[2] - cyaw[j])), 'behind', o); continue
            aside = abs(dy * c0 - dx * s0)
            if o[5] < .5 or ahead < 0 and along > .5 and aside < 1.3: continue   # who stands and is not in the way; who comes right behind looks out for us, but not who drives beside us
            until = 1.8 if along < -.75 else 3. if along > .8 else max(1.5, LOOK - .15 * max(0., self.waited - 6)); quick = max(2., float(w.top[min(b, i + 6)])); x, y, turn, clash = o[0], o[1], o[2], None
            for n in range(1, int(until / .3) + 1):
                t = .3 * n; f = self.flow(x, y)
                if f is not None and math.cos(f - turn) > .55: turn = f
                x += .3 * o[5] * math.cos(turn); y += .3 * o[5] * math.sin(turn); p = (x, y, turn, o[3] + .5 * o[5], o[4])
                m0, m1 = (min(max(v, 0) * q + .8 * q * q, quick * q) for q in (max(0., t - .4), t + .4)); q0, q1 = np.searchsorted(s, (m0, m1)); q1 = min(q1 + 1, len(s))
                if q0 >= len(s): break
                if boxes(cx[q0:q1], cy[q0:q1], cyaw[q0:q1], p, LONG + .4, WIDE + .5).any(): clash = t; break
            if clash:   # where does my way enter the strip he will sweep until a moment after we would meet?
                x, y, turn, strip = o[0], o[1], o[2], np.zeros(len(s), bool)
                for n in range(int(clash / .3) + 4):
                    strip |= boxes(cx, cy, cyaw, (x, y, turn, o[3] + .3 * o[5], o[4]), LONG + .3, WIDE + .5); f = self.flow(x, y)
                    if f is not None and math.cos(f - turn) > .55: turn = f
                    x += .3 * o[5] * math.cos(turn); y += .3 * o[5] * math.sin(turn)
                gap = float(s[int(strip.argmax())]) if strip.any() else m0
                if gap > v * v / (2 * FIRM) or v < .3: hold(max(0., gap - 1.), 0., 'giving way', o)
                elif along > .8: hold(max(.5, v - 1.2) ** 2 / (2 * SOFT), 0., 'giving way', o)   # too late to stop before it: at least let him get ahead
        if seen is not None and len(seen):
            q = seen[(np.hypot(seen[:, 0] - me[0], seen[:, 1] - me[1]) < far + 3)]
            for o in boxes_near:   # what we know about already
                if len(q): u, z = q[:, 0] - o[0], q[:, 1] - o[1]; c, e = math.cos(o[2]), math.sin(o[2]); q = q[(np.abs(u * c + z * e) > o[3] / 2 + .5 + .12 * o[5]) | (np.abs(z * c - u * e) > o[4] / 2 + .5)]
            if len(q):
                n = min(len(s), int((v * v / (2 * SOFT) + 3) * 2) + 2); c, e = np.cos(cyaw[:n, None]), np.sin(cyaw[:n, None]); u, z = q[None, :, 0] - cx[:n, None], q[None, :, 1] - cy[:n, None]
                inside = (np.abs(u * c + z * e) < LONG / 2 + .1) & (np.abs(z * c - u * e) < WIDE / 2 + .06); hit = inside.any(1)
                if hit.any(): j = int(hit.argmax()); hold(float(s[j]) - .6, 0., 'blocked', q[int(inside[j].argmax())])
        return top, why


def unknown(driver, others, seen):
    """What the map does not have, as edges: vehicles that stand near, and what the laser hit in front."""
    x, y = driver.cx[driver.i], driver.cy[driver.i]; out = [box_edges(o[0], o[1], o[2], o[3] + .2, o[4] + .2) for o in others if o[5] < .3 and math.hypot(o[0] - x, o[1] - y) < 40]
    if driver.state == 'blocked' and seen is not None and driver.blocker is not None: out += [box_edges(q[0], q[1], 0., .3, .3) for q in seen[np.hypot(*(seen - driver.blocker).T) < 2.5]]
    return np.concatenate(out) if out else np.zeros((0, 4))


def again(planner, driver, me, goal, yaw, extra):
    """It does not get on, or it has left its way: another way around what stands there, or else a little back, so that the others can go."""
    from .plan import NoWay
    try: return Driver(planner.plan(me, goal, yaw, extra), planner.heading)
    except NoWay:
        if driver.state == 'lost': raise
        return Driver(planner.back(driver.way, driver.i), planner.heading)
