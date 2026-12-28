"""The way for the tuk-tuk, numbers only, no ROS.
On the streets it follows the lanes of the traffic: one-way streets, turning lanes and stop lines come with them. Off the streets (the square, the gate,
a yard) it searches a way that three wheels can really drive (hybrid A*: x, y and where the nose points), forwards and, if it must, backwards.
A way is a line for the REAR AXLE. Every way is checked with the true walls before it is given out."""
import heapq, math
import numpy as np
from yipeng_city.town import into, room
from yipeng_traffic.sim import Traffic
from yipeng_tuktuk.body import AXLE, LONG, WIDE

BEND = .36                              # 1 / metres: the tightest bend planned; the wheel could do 0.40
CIRCLES, RADIUS = (-.17, .88, 1.93), .97   # the body as three circles, seen from the rear axle
KEEP = .16                              # metres to stay away from everything, at least
FINE, CELL = .25, .5


class NoWay(Exception): pass


class Way:
    """A line of the rear axle, half a metre from point to point. dir: 1 ahead, -1 backwards; top: how fast at most;
    stops: [(metres, (crossing, axis, both))], where the nose must not go at red; pieces: [(first, last)], one for each direction; the point where it
    turns back ends one piece and begins the next, and dir there is still the old one."""
    def __init__(self, p, dir, top, stops=()):
        self.p, self.dir, self.top, self.stops = np.asarray(p, float), np.asarray(dir), np.asarray(top, float), list(stops)
        d = np.hypot(*np.diff(self.p, axis=0).T); self.s = np.concatenate([[0], np.cumsum(d)]); self.length = float(self.s[-1])
        t = np.gradient(self.p, axis=0); self.yaw = np.arctan2(t[:, 1], t[:, 0]) + np.where(self.dir < 0, math.pi, 0)
        cusp = np.flatnonzero(np.diff(self.dir)); self.pieces = list(zip([0, *cusp], [*cusp, len(self.p) - 1]))
        for a, b in self.pieces:   # the direction of the line at a cusp is that of its own piece
            if b > a:
                q = np.gradient(self.p[a:b + 1], axis=0); y = np.arctan2(q[:, 1], q[:, 0]) + (math.pi if self.dir[min(a + 1, b)] < 0 else 0); self.yaw[a:b] = y[:-1]
                if b == len(self.p) - 1: self.yaw[b] = y[-1]


class Around:
    """The ground around a place: how much room there is (every 25 cm), what it costs to drive there and which way the traffic goes (every 50 cm)."""
    def __init__(self, plan, x, y, half, extra=None):
        half = math.ceil(half); self.x0, self.y0, self.half = x - half, y - half, half; n = self.n = int(2 * half / FINE)
        seg = np.concatenate([s for s in (plan.walls, plan.shores, extra) if s is not None])
        lo, hi = np.minimum(seg[:, :2], seg[:, 2:]), np.maximum(seg[:, :2], seg[:, 2:]); seg = seg[((lo < (x + half, y + half)) & (hi > (x - half, y - half))).all(1)]
        solid = np.zeros((n, n), bool)
        k = np.maximum(2, np.ceil(np.hypot(seg[:, 2] - seg[:, 0], seg[:, 3] - seg[:, 1]) / .12).astype(int))
        if len(seg):
            t = np.concatenate([np.linspace(0, 1, q) for q in k])[:, None]; s = np.repeat(seg, k, 0); c = ((s[:, :2] + (s[:, 2:] - s[:, :2]) * t - (self.x0, self.y0)) / FINE).astype(int)
            c = c[((c >= 0) & (c < n)).all(1)]; solid[c[:, 1], c[:, 0]] = True
        far = 11; near = np.full((n, n), (far + 1) * FINE, np.float32)
        rings = sorted(((math.hypot(max(0, abs(i) - .5), max(0, abs(j) - .5)) * FINE, i, j) for i in range(-far, far + 1) for j in range(-far, far + 1) if math.hypot(i, j) <= far), reverse=True)
        for d, i, j in rings:   # the farthest first, so that the nearest has the last word
            a = solid[max(0, -j):n - max(0, j), max(0, -i):n - max(0, i)]; near[max(0, j):n - max(0, -j), max(0, i):n - max(0, -i)][a] = d
        self.room = near.tolist(); m = self.m = n // 2; self.wide = (near.reshape(n // 4, 4, n // 4, 4).max((1, 3)) > RADIUS + KEEP).tolist()   # metre by metre: is there a spot where the body fits?
        gx = np.clip(((self.x0 + CELL * (np.arange(m) + .5) - plan.origin[0]) / plan.res).astype(int), 0, plan.cost.shape[1] - 1); gy = np.clip(((self.y0 + CELL * (np.arange(m) + .5) - plan.origin[1]) / plan.res).astype(int), 0, plan.cost.shape[0] - 1)
        self.cost = plan.cost[np.ix_(gy, gx)].tolist(); self.flow = plan.flow[np.ix_(gy, gx)].tolist()

    def free(self, x, y):
        i, j = int((x - self.x0) / FINE), int((y - self.y0) / FINE); return self.room[j][i] if 0 <= i < self.n and 0 <= j < self.n else 0.
    def body(self, x, y, yaw):
        c, s = math.cos(yaw), math.sin(yaw); return min(self.free(x + o * c, y + o * s) for o in CIRCLES)

    def spread(self, seeds):
        """What it costs to get from the seeds [(x, y, cost)] to every metre around, without looking where the nose points. {(i, j): cost}, 1 m cells."""
        m = int(2 * self.half); best, todo, wide, cost = {}, [(c, int(x - self.x0), int(y - self.y0)) for x, y, c in seeds], self.wide, self.cost; heapq.heapify(todo)
        while todo:
            c, i, j = heapq.heappop(todo)
            if (i, j) in best: continue
            best[i, j] = c
            for di, dj, l in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.42), (1, -1, 1.42), (-1, 1, 1.42), (-1, -1, 1.42)):
                a, b = i + di, j + dj
                if 0 <= a < m and 0 <= b < m and (a, b) not in best and wide[b][a]: heapq.heappush(todo, (c + l * cost[2 * b][2 * a], a, b))
        return best
    def at(self, best, x, y): return best.get((int(x - self.x0), int(y - self.y0)), math.inf)

    def search(self, start, ahead, done, most=24000, eager=1.35):
        """Hybrid A*. start (x, y, yaw) of the rear axle; ahead: what `spread` gave from the goal; done(x, y, yaw) -> what to give back, or None."""
        STEP, TURNS = .75, 36; bends = (-BEND, -BEND / 2, 0., BEND / 2, BEND); floor, cos, sin = math.floor, math.cos, math.sin
        key = lambda x, y, a, d: (int(x * 2), int(y * 2), floor((a % (2 * math.pi)) / (2 * math.pi) * TURNS), d)
        first = self.body(*start); nodes, todo, seen, tries = [(start, 1, 0., -1)], [(self.at(ahead, start[0], start[1]), 0)], {}, 0
        if first < RADIUS: need = max(.5, first - .02)   # it stands close to something: at first it may stay that close
        else: need = RADIUS + KEEP
        while todo and tries < most:
            _, n = heapq.heappop(todo); (x, y, a), d, bend, parent = nodes[n][:4]; k = key(x, y, a, d)
            if k in seen: continue
            g = nodes[n][4] if n else 0.; seen[k] = g; tries += 1; end = done(x, y, a)
            if end is not None and d == 1:
                out = []
                while n >= 0: out.append((*nodes[n][0], nodes[n][1])); n = nodes[n][3]
                return out[::-1], end, tries
            for way in (1, -1):
                for b in bends:
                    t = a + way * STEP * b; h = (a + t) / 2; u, v = x + way * STEP * cos(h), y + way * STEP * sin(h); r = self.body(u, v, t)
                    if r < RADIUS + KEEP and r < min(need, RADIUS + KEEP) and not (r > self.body(x, y, a)): continue
                    h2 = self.at(ahead, u, v)
                    if h2 == math.inf: continue
                    i, j = int((u - self.x0) * 2), int((v - self.y0) * 2); c = STEP * self.cost[j][i]; f = self.flow[j][i]
                    if f < 9 and cos(t - f) * way < -.25: c *= 5   # against the traffic
                    c *= 1 if way > 0 else 2.6
                    c += abs(b) * .6 + abs(b - bend) * .5 + (6 if way != d else 0) + max(0., 1.9 - r) * .7
                    if key(u, v, t, way) in seen: continue
                    nodes.append(((u, v, t), way, b, n, g + c)); heapq.heappush(todo, (g + c + eager * h2, len(nodes) - 1))
        raise NoWay(f'no way found after {tries} looks')


class Planner:
    def __init__(self, town):
        self.town, self.walls, self.shores = town, town.walls, town.shores; self.net = Traffic(town.roads, town.vehicles, 0, walls=town.walls); self.lanes = self.net.lanes
        m = np.load(town.dir / 'map.npz'); cells = m['cells']; self.res, self.origin = float(m['resolution']), m['origin']
        self.cost = np.where(cells < 5, 1., np.where(cells < 20, 1.3, np.where(cells < 45, 1.8, 4.))).astype(np.float32); self.flow = np.full(cells.shape, 9., np.float32)
        def paint(sheet, p, values, wide):
            c = ((p - self.origin) / self.res).astype(int); r = int(wide / self.res)
            for i in range(-r, r + 1):
                for j in range(-r, r + 1):
                    if i * i + j * j > r * r + 1: continue
                    q = c + (i, j); ok = ((q >= 0) & (q < cells.shape[::-1])).all(1); sheet[q[ok, 1], q[ok, 0]] = values[ok] if np.ndim(values) else values
        from yipeng_traffic.sim import even
        for s in self.net.streets:   # stalls stand in the walking streets: only if there is no other way
            if s['shut']: paint(self.cost, even(self.net.nodes[s['nodes']]), 5., s['width'] / 2)
        for t in self.lanes: d = np.gradient(t.p, axis=0); paint(self.flow, t.p, np.arctan2(d[:, 1], d[:, 0]).astype(np.float32), 1.25)
        self.pts = np.concatenate([t.p for t in self.lanes]); self.of = np.repeat(np.arange(len(self.lanes)), [len(t.p) for t in self.lanes]); self.nr = np.concatenate([np.arange(len(t.p)) for t in self.lanes])
        self.index = {t: i for i, t in enumerate(self.lanes)}

    def heading(self, x, y):
        """Which way the traffic goes at a spot, None beside the lanes."""
        i, j = int((x - self.origin[0]) / self.res), int((y - self.origin[1]) / self.res)
        f = self.flow[j, i] if 0 <= j < self.flow.shape[0] and 0 <= i < self.flow.shape[1] else 9.; return float(f) if f < 9 else None

    # ---------- on the streets
    def _wait(self, t): return 9. if t.light else 0.
    def _speed(self, t): return min(9., self.net.streets[t.street]['speed'] * .9)
    def _routes(self, begin):
        """begin {lane: seconds to reach its END}. For every lane the seconds to its end and how one came: (lane before, turn, changed from)."""
        best, how, todo = {}, {}, [(c, self.index[t], None) for t, c in begin.items()]; heapq.heapify(todo)
        while todo:
            c, i, h = heapq.heappop(todo); t = self.lanes[i]
            if t in best: continue
            best[t] = c; how[t] = h
            for turn in t.turns:
                start = c + self._wait(t) + turn.len / 5 + (0 if abs(turn.angle) < .6 else 1.5 if turn.angle > 0 else 4 if turn.angle > -2.5 else 15); to = turn.to; run = to.len / self._speed(to)
                if to not in best: heapq.heappush(todo, (start + run, self.index[to], (t, turn, None)))
                if to.len > 40:
                    for q in to.sisters:
                        if q is not to and abs(q.lane - to.lane) == 1 and q not in best: heapq.heappush(todo, (start + run + 3, self.index[q], (t, turn, to)))
        return best, how

    def _points(self, x, y, half):
        k = np.flatnonzero((np.abs(self.pts - (x, y)) < half - 4).all(1)); return [(self.lanes[self.of[i]], int(self.nr[i]), *self.pts[i]) for i in k[::2]]

    # ---------- from here to there
    def plan(self, start, goal, goal_yaw=None, extra=None):
        """start (x, y, yaw) and goal (x, y) of the MIDDLE of the tuk-tuk; extra: edges of things that are not on the map. Gives a Way."""
        x, y, yaw = start; rear = (x - AXLE * math.cos(yaw), y - AXLE * math.sin(yaw), yaw); gyaw = goal_yaw
        gr = (goal[0] - AXLE * math.cos(gyaw), goal[1] - AXLE * math.sin(gyaw)) if gyaw is not None else goal
        near = math.hypot(goal[0] - x, goal[1] - y); tries = []
        if near < .3: raise NoWay('it stands there already')
        if near < 95:
            try: tries.append(self._direct(rear, gr, gyaw, near, extra))
            except NoWay: pass
        if near > 60 or not tries:
            try: tries.append(self._street(rear, gr, gyaw, extra))
            except NoWay as e:
                if not tries: raise e
        cost, way = min(tries, key=lambda t: t[0]); return way

    def _direct(self, rear, gr, gyaw, near, extra):
        a = Around(self, (rear[0] + gr[0]) / 2, (rear[1] + gr[1]) / 2, near / 2 + 28, extra)
        path, _, _ = a.search(rear, a.spread([(*gr, 0.)]), self._there(gr, gyaw if self._kerb(gr, gyaw) else None)); way = self._way([self._free(path)], extra)
        return way.length / 3.5 + 8 * (len(way.pieces) - 1) + self._against(a, path), way
    def _against(self, a, path):
        return sum(3. for x, y, t, d in path if (f := a.flow[int((y - a.y0) * 2)][int((x - a.x0) * 2)]) < 9 and math.cos(t - f) * d < -.25)

    def _there(self, gr, gyaw):
        return lambda x, y, a: True if math.hypot(x - gr[0], y - gr[1]) < .55 and (gyaw is None or math.cos(a - gyaw) > .94) else None

    def _kerb(self, gr, gyaw):
        """The lanes one stops beside, when the goal lies at a kerb: {lane: how far along it}."""
        if gyaw is None: return {}
        out = {}
        for i in np.flatnonzero(np.hypot(*(self.pts - gr).T) < 3.8):
            t, k = self.lanes[self.of[i]], int(self.nr[i]); u = t.p[min(k + 1, t.n)] - t.p[max(k - 1, 0)]
            if math.cos(math.atan2(u[1], u[0]) - gyaw) > .9: out[t] = max(out.get(t, 0), k)
        return out

    def _street(self, rear, gr, gyaw, extra):
        kerb = self._kerb(gr, gyaw)
        if not kerb: gyaw = None   # in a yard or a lane without traffic it may stand as it comes
        for half in (55, 110, 165):
            a, b = Around(self, *rear[:2], half, extra), Around(self, *gr, half, extra); out, back = a.spread([(*rear[:2], 0.)]), b.spread([(*gr, 0.)])
            join = [(a.at(out, u, v) / 2.2 + (1.5 * (1 - math.cos(math.atan2(v - rear[1], u - rear[0]) - rear[2])) if math.hypot(u - rear[0], v - rear[1]) > 2 else 0), t, i) for t, i, u, v in self._points(*rear[:2], half) if t.len - i * t.step > 6]
            leave = [(b.at(back, u, v) / 2.2, t, i) for t, i, u, v in self._points(*gr, half) if not kerb or t in kerb and i <= kerb[t]]
            join = [j for j in join if j[0] < math.inf]; leave = [l for l in leave if l[0] < math.inf]
            if join and leave: break
        else: raise NoWay('no street near enough')
        begin, first = {}, {}
        for c, t, i in join:
            e = c + (t.len - i * t.step) / self._speed(t)
            if e < begin.get(t, math.inf): begin[t] = e; first[t] = i
        best, how = self._routes(begin); options = []
        for c, t, i in leave:
            s = i * t.step
            for turn_from, turn in self._into(t):
                if turn_from in best: options.append((best[turn_from] + self._wait(turn_from) + turn.len / 5 + s / self._speed(t) + c, t, i, (turn_from, turn)))
            if t in first and i - first[t] > 4: options.append((begin[t] - (t.len - s) / self._speed(t) + c, t, i, None))
        options.sort(key=lambda o: o[0]); last = NoWay('the streets do not lead there'); tried = []
        for cost, t, i, h in options:
            if any(t is u and abs(i - j) < 25 for u, j in tried): continue
            tried.append((t, i))
            if len(tried) > 4: break
            try: return cost, self._build(a, b, rear, gr, gyaw, first, how, t, i, h, back, extra)
            except NoWay as e: last = e
        raise last

    def _into(self, t):
        if not hasattr(self, 'before'):
            self.before = {}
            for l in self.lanes:
                for q in l.turns: self.before.setdefault(q.to, []).append((l, q))
        return self.before.get(t, [])

    def _build(self, a, b, rear, gr, gyaw, first, how, last, i_out, h, back, extra):
        chain = []   # from the back: (lane, from metre or None for its beginning, to metre or None for its end, changed from)
        t, h2, out = last, (h[0], h[1], None) if h else None, i_out * last.step
        while True:
            chain.append((t, h2, out)); out = None
            if h2 is None: break
            t = h2[0]; h2 = how[t]
        chain.reverse(); t0 = chain[0][0]; i0 = first[t0]
        # onto the first lane: anywhere in the first metres after the best spot
        stop = chain[0][2] if chain[0][2] is not None else t0.len; i1 = min(len(t0.p) - 1, i0 + 30, int(stop / t0.step)); cells = {}
        for i in range(max(0, i0 - 3), i1 + 1):
            ux, uy = t0.p[min(i + 1, t0.n)] - t0.p[max(i - 1, 0)]; q = math.atan2(uy, ux)
            for dx in (-.5, 0, .5):
                for dy in (-.5, 0, .5):
                    if math.hypot(dx, dy) < .6: cells.setdefault((int((t0.x[i] + dx) * 2), int((t0.y[i] + dy) * 2)), (i, q))
        def on(x, y, yaw):
            c = cells.get((int(x * 2), int(y * 2))); return c[0] if c and math.cos(yaw - c[1]) > .985 else None
        path, i, _ = a.search(rear, a.spread([(t0.x[k], t0.y[k], .3 * abs(k - i0)) for k in range(i0, i1 + 1)]), on); parts = [self._free(path)]; s = (i + 2) * t0.step
        for n, (t, h2, out) in enumerate(chain):
            if n:
                turn, was = h2[1], h2[2]; parts.append((turn.p, turn.cap, None, 1)); s = 0.
                if was: q = np.linspace(0, 1, len(t.p)); w = np.clip((q * t.len - 8) / 16, 0, 1); w = (w * w * (3 - 2 * w))[:, None]; line = np.stack([np.interp(q, np.linspace(0, 1, len(was.p)), was.p[:, k]) for k in (0, 1)], 1) * (1 - w) + t.p * w
                else: line = t.p
            else: line = t.p
            j0, j1 = min(len(line) - 1, math.ceil(s / t.step)), len(line) - 1 if out is None else max(math.ceil(s / t.step) + 1, int(out / t.step) - 7)
            if j1 > j0: parts.append((line[j0:j1 + 1], np.minimum(t.cap[j0:j1 + 1], self._speed(t)), t.light if out is None else None, 1))
        end = parts[-1][0]; q = end[-1] - end[-2]; pose = (*end[-1], math.atan2(q[1], q[0]))
        path, _, _ = b.search(pose, back, self._there(gr, gyaw)); parts.append(self._free(path)); return self._way(parts, extra)

    def _free(self, path): return np.array([p[:2] for p in path]), np.array([3.2 if p[3] > 0 else 1.2 for p in path]), None, np.array([p[3] for p in path])

    def back(self, way, i, metres=4.5):
        """The same way, but first a few metres back where it came from: two who stand nose to nose do not get on otherwise."""
        a = max(0, i - int(metres * 2))
        if i - a < 3 or way.dir[min(i + 1, len(way.dir) - 1)] < 0 or (way.dir[a + 1:i + 1] < 0).any(): raise NoWay('no room to go back')
        at = [(way.p[int(np.searchsorted(way.s, x))], l) for x, l in way.stops if x > way.s[i]]
        new = self._line([(way.p[a:i + 1][::-1], np.full(i - a + 1, 1.3), None, np.full(i - a + 1, -1)), (way.p[a:], np.maximum(way.top[a:], .8), None, way.dir[a:])]); k = i - a; new.stops = []
        for q, l in at: k = k + int(np.hypot(*(new.p[k:] - q).T).argmin()); new.stops.append((float(new.s[k]), l))
        return self._finish(new)

    def _way(self, parts, extra=None): return self._finish(self._line(parts), extra)

    def _line(self, parts):
        """One line out of the parts, a point every half metre, the seams rounded."""
        pts, top, dirs, stops = [], [], [], []
        for p, cap, light, d in parts:
            d = np.broadcast_to(d, len(p)).copy()
            if len(d) > 1 and np.ndim(d): d[0] = d[1]
            pts.append(p); top.append(np.broadcast_to(cap, len(p))); dirs.append(d); stops.append((sum(map(len, pts)) - 1, light) if light else None)
        p, top, dirs = np.concatenate(pts), np.concatenate(top), np.concatenate(dirs); keep = np.concatenate([[True], np.hypot(*np.diff(p, axis=0).T) > .05]); at = np.cumsum(keep) - 1
        p, top, dirs = p[keep], top[keep], dirs[keep]; stops = [(at[i], l) for i, l in filter(None, stops)]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        marks = [0, *(np.flatnonzero(np.diff(dirs[1:])) + 1), len(p) - 1]; P, T, D = [], [], []; stops = [(s[i], l) for i, l in stops]
        for a, b in zip(marks, marks[1:]):   # piece by piece, so that the points where it turns back stay sharp
            if b <= a: continue
            q = np.linspace(s[a], s[b], max(2, math.ceil((s[b] - s[a]) / .5) + 1)); line = np.stack([np.interp(q, s, p[:, k]) for k in (0, 1)], 1)
            for _ in range(6): line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
            f = 1 if P else 0; P.append(line[f:]); T.append(np.interp(q, s, top)[f:]); D.append(np.full(len(q) - f, dirs[min(a + 1, len(dirs) - 1)]))
        if not P: raise NoWay('a way without a single metre')
        way = Way(np.concatenate(P), np.concatenate(D), np.concatenate(T)); f = way.length / max(s[-1], 1e-9); way.stops = [(x * f, l) for x, l in stops]
        return way

    def _finish(self, way, extra=None, first=0):
        """Every metre with the true walls; where it is too tight another way around is searched. Then how fast one may go."""
        for _ in range(8):
            way.room = self.rooms(way, extra); bad = np.flatnonzero(way.room < min(KEEP, .1) + .02)
            if first: bad = bad[bad >= first]
            if not len(bad): break
            end = bad[0]
            for k in bad:
                if k - end > 24: break
                end = k
            way = self.detour(way, int(bad[0]), int(end), extra)
        else: raise NoWay(f'the way touches something at {way.p[way.room.argmin()].round(1)}')
        for a, b in way.pieces:
            y = np.unwrap(way.yaw[a:b + 1]); w = 3
            if len(y) > 2 * w: k = np.abs(y[2 * w:] - y[:-2 * w]) / np.maximum(way.s[a + 2 * w:b + 1] - way.s[a:b + 1 - 2 * w], .1); way.top[a + w:b + 1 - w] = np.minimum(way.top[a + w:b + 1 - w], np.sqrt(1.9 / np.maximum(k, 1e-3)))
        way.top = np.minimum(way.top, np.interp(way.room, [.1, .3, .7, 1.2], [1.2, 2., 3.6, 12.])); self._brake(way); return way

    def detour(self, way, bad0, bad1, extra=None, before=26, after=26):
        """The same way, but around whatever is in the way between the points bad0 and bad1 (half metres)."""
        i0, i1 = max(0, bad0 - before), min(len(way.p) - 1, bad1 + after); last = i1 == len(way.p) - 1; j1 = min(len(way.p) - 1, i1 + 24)
        mid = (way.p[i0] + way.p[i1]) / 2; a = Around(self, *mid, float(np.hypot(*(way.p[i0] - way.p[j1]))) / 2 + 24, extra); cells = {}
        for i in range(i1, j1 + 1):
            for dx, dy in ((0, 0), (.4, 0), (-.4, 0), (0, .4), (0, -.4)): cells.setdefault((int((way.p[i][0] + dx) * 2), int((way.p[i][1] + dy) * 2)), i)
        def on(x, y, yaw):
            i = cells.get((int(x * 2), int(y * 2))); return i if i is not None and math.cos(yaw - way.yaw[i]) > (.94 if last else .98) else None
        path, i, _ = a.search((*way.p[i0], way.yaw[i0]), a.spread([(*way.p[k], .4 * (k - i1)) for k in range(i1, j1 + 1)]), on)
        line = np.array([q[:2] for q in path]); d = np.array([q[3] for q in path]); d[0] = d[min(1, len(d) - 1)]; parts, at = [], [(way.p[int(np.searchsorted(way.s, x))], l) for x, l in way.stops]
        if i0 > 0: parts.append((way.p[:i0], way.top[:i0], None, way.dir[:i0]))
        parts.append((line, np.where(d > 0, np.minimum(4.5, max(3.2, way.top[i0:i + 1].min())), 1.2), None, d))
        if i + 2 < len(way.p): parts.append((way.p[i + 2:], way.top[i + 2:], None, way.dir[i + 2:]))
        new = self._line(parts); new.stops = []; k = 0
        for q, l in at: k = k + int(np.hypot(*(new.p[k:] - q).T).argmin()); new.stops.append((float(new.s[k]), l))
        return new

    def rooms(self, way, extra=None):
        out = np.full(len(way.p), 9.); seg = np.concatenate([s for s in (self.walls, self.shores, extra) if s is not None]); lo, hi = np.minimum(seg[:, :2], seg[:, 2:]), np.maximum(seg[:, :2], seg[:, 2:])
        for a in range(0, len(way.p), 24):
            q = way.p[a:a + 24]; near = seg[((lo < q.max(0) + 6) & (hi > q.min(0) - 6)).all(1)]
            for i in range(a, min(a + 24, len(way.p))):
                yaw = way.yaw[i]; x, y = way.p[i] + AXLE * np.array([math.cos(yaw), math.sin(yaw)]); out[i] = min(9., room(into(near, x, y, yaw), LONG, WIDE))
        return out

    def _brake(self, way):
        for a, b in way.pieces: way.top[b] = min(way.top[b], .0 if b == len(way.p) - 1 else .0)
        d = np.diff(way.s)
        for i in range(len(d) - 1, -1, -1): way.top[i] = min(way.top[i], math.sqrt(way.top[i + 1] ** 2 + 2 * 1.5 * d[i]))
