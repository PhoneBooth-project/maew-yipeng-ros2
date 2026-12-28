"""Who drives in the streets, numbers only, no ROS. The rules are those of Traffic.luau of the Roblox version, made shorter:
a lane is a line of points a metre apart; at a corner a turn leads from the end of one lane to the beginning of another. Nobody enters a turn
without having been let in: not at a red light, not while somebody drives a turn that crosses it, not when there is no room behind it, and not
before the one who stands in front. Who was let in at green gives it back when it turns red and there is still time to stop.
Left out here: changing lanes, driving round what stands in the way, zebras. ENU, metres; Thailand drives on the left."""
import math, random
import numpy as np
from yipeng_city.town import light

PACE = dict(motorway=16, trunk=15, primary=13, secondary=12.5, tertiary=10.5, unclassified=8.5, residential=8, service=5)
SHARE = dict(car=.36, songthaew=.25, scooter=.29, tuktuk=.08, bus=.02)
WILL = dict(car=1, songthaew=.92, scooter=.98, tuktuk=.85, bus=.85)
ACCEL, BRAKE, HARD, GAP, HEADWAY, FREE = 1.9, 2.3, 7., 1.9, 1.15, 2.75


class Track:
    def __init__(self, street, lane=0, turn=False):
        self.street, self.lane, self.turn, self.cars = street, lane, turn, []
        self.light = self.joint = self.src = self.to = self.turns = None; self.exit = False; self.clash = {}
    def fill(self, p, speed, off=None):
        p = even(p)
        if off is not None:
            for _ in range(16): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
            d = np.gradient(p, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
            p = even(p + off * np.stack([-d[:, 1], d[:, 0]], 1))
        n = len(p) - 1; d = np.hypot(*np.diff(p, axis=0).T); self.len = float(d.sum()); self.n, self.step = n, self.len / n
        cap, w = np.full(n + 1, float(speed)), min(3, n // 2)
        for i in range(w, n + 1 - w):
            u, v = p[i] - p[i - w], p[i + w] - p[i]; bend = abs(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v))
            if bend > .02: cap[i] = min(speed, max(2.4, math.sqrt(2.5 * w / bend)))
        for i in range(n - 1, -1, -1): cap[i] = min(cap[i], math.sqrt(cap[i + 1] ** 2 + 2 * BRAKE * .8 * self.step))
        self.p, self.x, self.y, self.cap = p, p[:, 0].tolist(), p[:, 1].tolist(), cap.tolist()
        return self
    def at(self, s):
        u = s / self.step; i = min(self.n - 1, max(0, int(u))); t = u - i; x, y = self.x, self.y
        return x[i] + (x[i + 1] - x[i]) * t, y[i] + (y[i + 1] - y[i]) * t
    def way(self, last):
        i = self.n - 1 if last else 0; dx, dy = self.x[i + 1] - self.x[i], self.y[i + 1] - self.y[i]; d = math.hypot(dx, dy) or 1
        return dx / d, dy / d


def even(p):
    p = np.asarray(p, float); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); n = max(2, math.ceil(d[-1])); s = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1)


def gap(p, seg):
    """Metres between the points of a line and the nearest edge."""
    if not len(seg): return 9.
    a, d = seg[None, :, :2], (seg[:, 2:] - seg[:, :2])[None]; q = p[:, None] - a; k = np.clip((q * d).sum(2) / np.maximum((d * d).sum(2), 1e-9), 0, 1)
    return float(np.hypot(*(q - d * k[..., None]).transpose(2, 0, 1)).min())


def aside(p, seg, room=1.35):
    """The same bend, but `room` metres away from every edge where that can be done; its ends stay."""
    p = p.copy(); a, d = seg[None, :, :2], (seg[:, 2:] - seg[:, :2])[None]
    for _ in range(120):
        q = p[1:-1, None] - a; k = np.clip((q * d).sum(2) / np.maximum((d * d).sum(2), 1e-9), 0, 1); v = q - d * k[..., None]; r = np.hypot(v[..., 0], v[..., 1]); j = r.argmin(1); i = np.arange(len(r)); r = r[i, j]
        p[1:-1] += v[i, j] / np.maximum(r, 1e-6)[:, None] * (np.maximum(0, room - r) * .4)[:, None]; p[1:-1] = (p[:-2] + 4 * p[1:-1] + p[2:]) / 6
    return p


class Joint:
    def __init__(self): self.into, self.out, self.holders, self.waiting = [], [], [], []


class Car: pass


def streets(roads):
    """The rows of roads.json with names, and how far left of the middle lane 1 (at the kerb) lies."""
    for r in roads['streets']:
        kind, one, lanes, width, flags = roads['kinds'][r[0] % 10], r[2] == 1, r[3], r[4], r[5]
        pitch = min(3.3, width / (lanes if one else lanes * 2))
        left = (lanes - 1) * pitch / 2 if one else max(min(1.25, width / 2 - 1.1), min(width / 2 - 1.32, (lanes - 1) * pitch + 2.4))
        yield dict(kind=kind, name=roads['names'][r[1]], one=one, lanes=lanes, width=width, speed=9 if r[0] >= 10 else PACE.get(kind, 8), shut=bool(flags & 1), slim=bool(flags & 2), traffic=bool(flags & 4),
                   inner=bool(flags & 8), way=(not flags & 16, not one and not flags & 32), cut=(r[6], r[7]), light=(r[8], r[9]), nodes=r[10:], pitch=pitch, left=left)


class Traffic:
    def __init__(self, roads, vehicles, count=90, seed=1, walls=None):
        """walls: edges (n, 4) of what stands; turns that would lead through a house are left out."""
        self.roads, self.kinds, self.rng, self.time = roads, vehicles, random.Random(seed), 0.
        self.nodes = np.array(roads['nodes']).reshape(-1, 2); self.border = set(roads['border'])
        self.obstacles, self.cars, self.gone, self.lost = [], [], 0, 0   # obstacles: (x, y, yaw, half long, half wide, speed)
        self._lanes(); self._tidy(walls)
        names = list(SHARE); order = [k for k in names for _ in range(round(SHARE[k] * 100))]; self.rng.shuffle(order)
        self.fleet = [order[i % 100] for i in range(count)]
        self.paint = [self.rng.randrange(len(vehicles[k]['paints'])) for k in self.fleet]
        for i in range(count): self.put(i, anywhere=True)

    # ---------- lanes and corners
    def _lanes(self):
        joint, self.lanes, inner, self.streets = {}, [], {}, list(streets(self.roads))
        for group in self.roads['corners']:
            j = Joint()
            for n in group: joint[n] = j
        for i, s in enumerate(self.streets):
            if not s['traffic']: continue
            first, last = s['nodes'][0], s['nodes'][-1]
            for k in (0, 1):
                if not s['way'][k]: continue
                a, b = (first, last) if k == 0 else (last, first)
                if s['inner']: inner.setdefault(a, []).append(b); continue
                pts = self.nodes[s['nodes']][::1 if k == 0 else -1]; c0, c1 = s['cut'][::1 if k == 0 else -1]
                pts = cut(cut(pts, c0)[::-1], c1)[::-1]; ways, l = [], s['light'][1 - k]
                for lane in range(1, s['lanes'] + 1):
                    t = Track(i, lane).fill(pts, s['speed'], s['left'] - s['pitch'] * (lane - 1)); t.sisters = ways; t.exit = b in self.border; t.enter = a in self.border; t.forward = k == 0
                    if l >= 0: _, c, axis = self.roads['lights'][l]; t.light = (c, axis, self.roads['crossings'][c] == 1)
                    ways.append(t); self.lanes.append(t)
                if a not in self.border: joint.setdefault(a, Joint()).out.append((a, ways))
                if b not in self.border:
                    j = joint.setdefault(b, Joint()); j.into.append(ways)
                    for t in ways: t.joint, t.last = j, b
        def reach(n):
            seen, todo = {n}, [n]
            while todo:
                for m in inner.get(todo.pop(), []):
                    if m not in seen: seen.add(m); todo.append(m)
            return seen
        for t in self.lanes:
            t.turns = []
            if not t.joint: continue
            open_, m, u, rest, back = reach(t.last), len(t.sisters), t.way(True), [], []
            for a, ways in t.joint.out:
                if a not in open_ or ways[0].street == t.street and ways[0].forward != t.forward: continue
                v = ways[0].way(False); angle = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]); k = len(ways)   # to the left is positive
                if abs(angle) > 2.55: back.append((ways, angle, k)); continue
                to = min(k, t.lane) if abs(angle) < .6 else 1 if angle > 0 and t.lane == 1 else k if angle < 0 and t.lane == m else None
                if to: t.turns.append(self._turn(t, ways[to - 1], angle))
                else: rest.append((ways, angle, min(k, t.lane)))
            if not t.turns: t.turns = [self._turn(t, w[k - 1], a) for w, a, k in rest or back]

    def _tidy(self, walls):
        """Turns that cut the corner of a house swing out around it; if that does not help they go, if the lane has another one. And which turns lead over a lane where others drive or wait: `under` of that lane, `over` of the turn."""
        cells = {}
        for t in self.lanes:
            t.under = []
            for x, y in zip(t.x, t.y): cells.setdefault((int(x // 4), int(y // 4)), set()).add(t)
        lo, hi = (np.minimum(walls[:, :2], walls[:, 2:]), np.maximum(walls[:, :2], walls[:, 2:])) if walls is not None else (None, None); self.cut = 0
        for t in self.lanes if walls is not None else ():   # a lane of a narrow soi keeps away from the plaster, as far as the other side lets it
            seg = walls[((lo < t.p.max(0) + 3) & (hi > t.p.min(0) - 3)).all(1)]
            if not len(seg) or gap(t.p, seg) > 1.25: continue
            p = t.p.copy(); tight = [i for i in range(1, len(p) - 1) if gap(p[i:i + 1], seg) < 1.25]; runs = []
            for i in tight:
                if runs and i - runs[-1][1] < 12: runs[-1][1] = i
                else: runs.append([i, i])
            for a, b in runs: a, b = max(0, a - 8), min(len(p), b + 9); p[a:b] = aside(p[a:b], seg[((np.minimum(seg[:, :2], seg[:, 2:]) < p[a:b].max(0) + 3) & (np.maximum(seg[:, :2], seg[:, 2:]) > p[a:b].min(0) - 3)).all(1)], 1.3)
            t.fill(p, max(t.cap))
        for t in self.lanes:
            if walls is not None:
                near = lambda q: walls[((lo < q.p.max(0) + 3) & (hi > q.p.min(0) - 3)).all(1)]
                for q in t.turns:
                    if gap(q.p, near(q)) < 1.2: q.fill(aside(q.p, near(q)), max(q.cap))
                    if gap(q.p, near(q)) < .9:   # a sharp corner: all the way to where the two streets meet, and only then around
                        u, v, p0, p3 = q.src.way(True), q.to.way(False), q.p[0], q.p[-1]; cross = u[0] * v[1] - u[1] * v[0]; d = p3 - p0
                        if abs(cross) > .2:
                            k = (d[0] * v[1] - d[1] * v[0]) / cross; r = Track(q.street, turn=True)
                            if 0 < k < 25:
                                line = even(np.array([p0, p0 + k * np.array(u), p3]))
                                for _ in range(3): line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
                                if gap(line, near(q)) > gap(q.p, near(q)) + .2: q.fill(aside(line, near(q)), max(q.cap))
                good = [q for q in t.turns if gap(q.p, near(q)) > .9]; self.cut += len(t.turns) - len(good or t.turns); t.turns = good or t.turns
            for q in t.turns:
                q.over = []
                for l in {l for x, y in zip(q.x, q.y) for i in (-1, 0, 1) for j in (-1, 0, 1) for l in cells.get((int(x // 4) + i, int(y // 4) + j), ())} - {q.src, q.to}:
                    d = np.hypot(l.p[:, None, 0] - q.p[None, :, 0], l.p[:, None, 1] - q.p[None, :, 1]).min(1); k = np.flatnonzero(d < 1.7)
                    if len(k): q.over.append((l, k[0] * l.step, k[-1] * l.step)); l.under.append(q)

    def _turn(self, a, b, angle):
        t = Track(b.street, turn=True); t.src, t.to, t.joint, t.angle = a, b, a.joint, angle
        p0, p3, u, v = a.p[-1], b.p[0], np.array(a.way(True)), np.array(b.way(False)); d = p3 - p0; l = float(np.hypot(*d)) or .1; ha = hb = l * .4; cross = u[0] * v[1] - u[1] * v[0]
        if abs(cross) > .3: ha, hb = (min(l * .6, max(l * .12, q / cross * .62)) for q in (d[0] * v[1] - d[1] * v[0], u[0] * d[1] - u[1] * d[0]))
        k = np.linspace(0, 1, 25)[:, None]; r = 1 - k
        return t.fill(r ** 3 * p0 + 3 * r * r * k * (p0 + u * ha) + 3 * r * k * k * (p3 - v * hb) + k ** 3 * p3, min(self.streets[a.street]['speed'], self.streets[b.street]['speed']))

    def crossed(self, a, b):
        if b not in a.clash: a.clash[b] = b.clash[a] = bool((((a.p[:, None] - b.p[None]) ** 2).sum(2) < FREE ** 2).any())
        return a.clash[b]

    # ---------- coming and going
    def put(self, i, anywhere=False):
        kind = self.fleet[i]; size = self.kinds[kind]; half = size['long'] / 2
        lanes = [t for t in self.lanes if (anywhere or t.enter) and t.len > size['long'] + 8 and (kind != 'bus' or self.streets[t.street]['width'] > 6.5)]
        for _ in range(12):
            t = self.rng.choices(lanes, [t.len * (3 if self.streets[t.street]['width'] > 6.5 else 1) for t in lanes])[0]
            s = self.rng.uniform(half, t.len - half - 1) if anywhere else half; x, y = t.at(s)
            if any(abs(c.s - s) < c.half + half + 6 for c in t.cars) or any(math.hypot(x - o[0], y - o[1]) < 40 for o in self.obstacles) or any(math.hypot(x - c.x, y - c.y) < c.half + half + 1 for c in self.cars): continue
            c = Car(); c.id, c.kind, c.paint, c.half, c.w, c.track, c.s = i, kind, self.paint[i], half, size['wide'] / 2, t, s
            c.v, c.will, c.plan, c.trail, c.held, c.asked, c.still, c.why, c.acc = t.cap[int(s / t.step)] * .6, WILL[kind] * self.rng.uniform(.88, 1.06), [], [], [], None, 0., '', 0.
            t.cars.append(c); self.cars.append(c); self._place(c); return c
        return None

    def drop(self, c):
        c.track.cars.remove(c); self.cars.remove(c)
        for t in c.held: t.joint.holders.remove((c, t))
        for t in {id(q): q for q in [c.track, *c.plan]}.values():
            if t.joint and c in t.joint.waiting: t.joint.waiting.remove(c)
        self.gone += 1

    def _place(self, c):
        def on(s):
            t = c.track
            if s < 0 and c.trail: t = c.trail[-1]; s += t.len
            elif s > t.len and c.plan: s -= t.len; t = c.plan[0]
            return t.at(s)
        a = c.half * .62; fx, fy = on(c.s + a); bx, by = on(c.s - a)
        c.x, c.y, c.yaw = (fx + bx) / 2, (fy + by) / 2, math.atan2(fy - by, fx - bx)

    def _plan(self, c):
        ahead = c.track.len - c.s + sum(t.len for t in c.plan)
        while len(c.plan) < 2 or ahead < 60 and len(c.plan) < 8:
            last = c.plan[-1] if c.plan else c.track
            if last.turn: t = last.to
            elif not last.turns: return
            else:
                w = []
                for q in last.turns:
                    wide = self.streets[q.to.street]['width'] > 6.5; k = (5 if abs(q.angle) < .6 else 2 if q.angle > 0 else 1.4) * (2 if wide else 1)
                    if c.kind == 'bus' and not wide: k *= .01
                    if abs(q.angle) > 2.5: k *= .05
                    if any(u.v < 2 for u in q.to.cars): k *= .25
                    w.append(k)
                t = self.rng.choices(last.turns, w)[0]
            c.plan.append(t); ahead += t.len

    # ---------- may I?
    def _able(self, c, turn, dist):
        lane = turn.src
        if lane.light:
            state, left = light(self.time, *lane.light)
            if state == 0 or state == 1 and dist > c.v ** 2 / (2 * 3.5): c.why = 'light'; return False
        tail = min([u.s - u.half for u in turn.to.cars] or [turn.to.len])
        for u, q in turn.joint.holders:
            if u is not c and q.to is turn.to and u.track is not turn.to: tail -= 2 * u.half + 1.5
        if tail < min(2 * c.half + 2, turn.to.len): c.why = 'room'; return False
        return True

    def _ask(self, c, turn, dist):
        j = turn.joint
        if c not in j.waiting: j.waiting.append(c); c.asked = self.time
        if not self._able(c, turn, dist): return False
        for u, q in j.holders:
            if u is not c and q.src is not turn.src and self.crossed(turn, q): c.why = 'crossing'; return False
        if any(self._comes(c, turn, o) for o in self.obstacles): c.why = 'crossing'; return False
        for l, a, b in turn.over:   # somebody drives or waits on a lane this turn leads over
            if any(u.s + u.half + 1 > a - 2.2 * u.v and u.s - u.half - 1 < b for u in l.cars): c.why = 'crossing'; return False
        for u in j.waiting:   # who has waited long and could go comes first
            if u is c or not u.asked or u.asked >= c.asked or self.time - u.asked < 10: continue
            q = next((q for q in u.plan if q.turn), None)
            if q and u.track is q.src and q.src is not turn.src and u.v < 1 and self.crossed(turn, q) and self._able(u, q, 0): c.why = 'manners'; return False
        j.waiting.remove(c); j.holders.append((c, turn)); c.held.append(turn); return True

    def _comes(self, c, turn, o):
        """Will somebody who is not one of us (the tuk-tuk, a player of the web game) be on this turn in the next seconds? Then he goes first, unless he is behind us."""
        x, y, yaw, hl, hw, speed = o
        if (x - c.x) ** 2 + (y - c.y) ** 2 > 70 ** 2: return False
        co, si = math.cos(c.yaw), math.sin(c.yaw); ahead, beside = (x - c.x) * co + (y - c.y) * si, abs((y - c.y) * co - (x - c.x) * si)
        if math.cos(yaw - c.yaw) > .5 and ahead < (0 if beside < 1.3 else -c.half - hl): return False
        t = np.arange(0, 4.1, .4) if speed > .3 else np.zeros(1); px, py = x + math.cos(yaw) * speed * t, y + math.sin(yaw) * speed * t
        return bool((np.hypot(turn.p[:, None, 0] - px, turn.p[:, None, 1] - py) < hw + c.w + (.4 if speed > .3 else .1)).any())

    # ---------- one step
    def step(self, dt):
        self.time += dt
        for c in self.cars: self._look(c)
        for c in list(self.cars):
            c.v = max(0., c.v + c.acc * dt); c.s += c.v * dt
            while c.s > c.track.len and c.plan:
                c.s -= c.track.len; c.track.cars.remove(c); c.trail = [c.track]; c.track = c.plan.pop(0); c.track.cars.append(c)
            for t in [t for t in c.held if c.track is t.to and c.s > c.half + .5 or c.track is not t and c.track is not t.src and c.track is not t.to]: c.held.remove(t); t.joint.holders.remove((c, t))
            self._place(c); c.still = c.still + dt if c.v < .2 else 0.
            if c.track.exit and c.s > c.track.len - .5: self.drop(c)
            elif c.still > 90: self.lost += 1; self.drop(c)   # stuck for good: it goes, and is counted
        here = {c.id for c in self.cars}
        for i in range(len(self.fleet)):
            if i not in here and self.rng.random() < dt: self.put(i)

    def _look(self, c):
        self._plan(c); t, v, why = c.track, c.v, ''
        want = t.cap[min(t.n, int(c.s / t.step) + 1)] * c.will; gap, lead_v = 1e9, 0.
        def closer(g, u, w):
            nonlocal gap, lead_v, why
            if g < gap: gap, lead_v, why = g, u, w
        far = v * v / (2 * BRAKE) + 14; dist = -c.s; q = t; rest = iter(c.plan); first = True
        while q and dist < far:
            for u in q.cars:
                if u is not c and (not first or u.s > c.s): closer(dist + u.s - u.half - c.half, u.v, 'car')
            end = dist + q.len
            nxt = next(rest, None)
            if not first: want = min(want, math.sqrt((q.cap[0] * c.will) ** 2 + 2 * BRAKE * .7 * max(0, dist)))
            if nxt and nxt in c.held and nxt.src is q and q.light and end - c.half + .3 > v * v / 7 and light(self.time, *q.light)[0] < 2: c.held.remove(nxt); nxt.joint.holders.remove((c, nxt))   # it turned red, and one can still stop
            if nxt and nxt.turn and nxt not in c.held:
                stop = end - c.half + .3; first_in_row = not any(u is not c and (q is not t or u.s > c.s) and not any(h.src is q for h in u.held) for u in q.cars)
                if stop > 30 + v or not first_in_row or not self._ask(c, nxt, max(0, stop)):
                    closer(max(.05, stop + GAP), 0., c.why if stop <= 30 + v else ''); break
            q, dist, first = nxt, end, False
        # those who left the same lane by another turn, until they are out of the way
        fork = t if t.turn else next((q for q in c.plan[:1] if q.turn), None)
        if fork:
            for q in fork.src.turns:
                if q is fork: continue
                for u in q.cars:
                    s = u.s - u.half; own = c.s if t is fork else c.s - t.len
                    if u.s > own and s < 12:
                        x, y = q.at(max(0, s)); a, b = fork.at(min(fork.len, max(0, s)))
                        if math.hypot(x - a, y - b) < c.w + u.w + .3: closer(s - own - c.half, u.v, 'car')
        for l in [t, *c.plan[:2]]:   # and those on a turn that leads over my lane
            for q in () if l.turn else l.under:
                for u in q.cars: self._obstacle(c, (u.x, u.y, u.yaw, u.half, u.w, u.v), far, closer)
        for o in self.obstacles: self._obstacle(c, o, far, closer)
        # Treiber's driver
        room = GAP + max(0., v * HEADWAY + v * (v - lead_v) / (2 * math.sqrt(ACCEL * BRAKE)))
        a = ACCEL * (1 - (v / max(.5, want)) ** 4) - (ACCEL * (room / max(.1, gap)) ** 2 if gap < 200 else 0)
        c.acc = max(-HARD, min(ACCEL, a)); c.why = why

    def _obstacle(self, c, o, far, closer):
        x, y, yaw, hl, hw, speed = o
        if (x - c.x) ** 2 + (y - c.y) ** 2 > (far + hl + 12) ** 2: return
        same = math.cos(yaw - c.yaw)
        if same > .5 and (x - c.x) * math.cos(c.yaw) + (y - c.y) * math.sin(c.yaw) < 0: return   # who comes from behind looks out for us
        if same < .8 and speed > .3: hl += speed * .45; x += math.cos(yaw) * speed * .45; y += math.sin(yaw) * speed * .45   # who crosses needs the next second too
        co, si = math.cos(yaw), math.sin(yaw); t, s, d, plan = c.track, c.s + c.half * .5, c.half * .5, iter(c.plan)
        while d < far:
            while s > t.len:
                s -= t.len; t = next(plan, None)
                if t is None: return
            px, py = t.at(s); dx, dy = px - x, py - y
            if abs(dx * co + dy * si) < hl + c.w + .25 and abs(dy * co - dx * si) < hw + c.w + .25:
                along = speed * math.cos(yaw - c.yaw); closer(max(.1, d - c.half), max(0., along), 'obstacle'); return
            s += .8; d += .8

    def touching(self):
        """Pairs whose bodies overlap: a check, not a rule."""
        out = []
        for i, a in enumerate(self.cars):
            for b in self.cars[i + 1:]:
                if (a.x - b.x) ** 2 + (a.y - b.y) ** 2 < (a.half + b.half) ** 2 and overlap((a.x, a.y, a.yaw, a.half, a.w), (b.x, b.y, b.yaw, b.half, b.w)): out.append((a, b))
        return out


def overlap(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    for yaw in (a[2], a[2] + math.pi / 2, b[2], b[2] + math.pi / 2):
        ux, uy = math.cos(yaw), math.sin(yaw); r = 0
        for q in (a, b): r += abs(math.cos(q[2] - yaw)) * q[3] + abs(math.sin(q[2] - yaw)) * q[4]
        if abs(dx * ux + dy * uy) >= r: return False
    return True


def cut(p, far):
    p = np.array(p, float)
    while far > 0 and len(p) > 1:
        d = np.hypot(*(p[1] - p[0]))
        if d > far or len(p) == 2: p[0] += (p[1] - p[0]) * min(.9, far / max(d, 1e-9)); break
        far -= d; p = p[1:]
    return p
