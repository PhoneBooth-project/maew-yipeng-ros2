"""python3 nav/lanes.py <out.geojson> [x0 y0 x1 y1]   the lanes of the town as a graph for the Route Server of Nav2: nodes along every lane, edges only the way the traffic goes.
Out of the open street data (OpenStreetMap), the same lanes the cars of yipeng_traffic drive. The box: which part of the town. Needs numpy, no ROS."""
import json, math, sys
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parent.parent / 'ws/src'; src = root if root.is_dir() else Path('/ws/src')
for p in ('yipeng_city', 'yipeng_traffic'): sys.path.insert(0, str(src / p))
from yipeng_city.town import Town
from yipeng_traffic.sim import Traffic

EVERY, BENT = 12., math.radians(9)   # a node at least every 12 m, and wherever the line has turned by 9 degrees


def corners(p):
    """The points of a line one needs to draw it again."""
    keep, last = [0], None
    for i in range(1, len(p) - 1):
        a, b = p[i] - p[keep[-1]], p[i + 1] - p[i]; turn = abs(math.remainder(math.atan2(b[1], b[0]) - math.atan2(a[1], a[0]), 2 * math.pi))
        if math.hypot(*a) > EVERY or (turn > BENT and math.hypot(*a) > 1.5): keep.append(i)
    return [*keep, len(p) - 1]


def graph(town, box=None, only=None):
    net = Traffic(town.roads, town.vehicles, 0, walls=town.walls); nodes, edges, ends, mine = [], [], {}, {}
    inside = lambda p: (box is None or (box[0] < p[0] < box[2] and box[1] < p[1] < box[3])) and (only is None or only(p))
    def node(p): nodes.append((round(float(p[0]), 2), round(float(p[1]), 2))); return len(nodes) - 1
    for t in net.lanes:
        if not all(inside(p) for p in (t.p[0], t.p[len(t.p) // 2], t.p[-1])): continue
        ids = [node(t.p[i]) for i in corners(t.p)]; mine[t] = ids; ends[t] = (ids[0], ids[-1]); edges += [(a, b, float(max(t.cap))) for a, b in zip(ids, ids[1:])]
    for t in ends:
        for q in t.turns:
            if q.to not in ends: continue
            ids = [ends[t][1], *(node(q.p[i]) for i in corners(q.p)[1:-1]), ends[q.to][0]]; edges += [(a, b, float(max(q.cap))) for a, b in zip(ids, ids[1:])]
        for s in t.sisters:   # to the lane beside it, on a long slant
            if s is t or s not in mine or abs(s.lane - t.lane) != 1: continue
            P = np.array([nodes[i] for i in mine[s]])
            for a in mine[t][:-1]:
                d = P - nodes[a]; along = d @ np.array(t.way(False)); ok = np.flatnonzero((along > 14) & (along < 30))
                if len(ok): edges.append((a, mine[s][int(ok[0])], float(max(t.cap))))
    return nodes, edges


def alive(nodes, edges):
    """Without the dead ends: only what still leads into the largest round trip of the graph. A box cuts lanes off, and whoever starts at such an end gets nowhere."""
    out, back = [[] for _ in nodes], [[] for _ in nodes]
    for a, b, _ in edges: out[a].append(b); back[b].append(a)
    def reach(start, to):
        seen, todo = {start}, [start]
        while todo:
            for n in to[todo.pop()]:
                if n not in seen: seen.add(n); todo.append(n)
        return seen
    left, best = set(range(len(nodes))), set()
    while left and len(left) > len(best):
        n = min(left); both = reach(n, out) & reach(n, back); best = max(best, both, key=len); left -= both
    keep = sorted(reach(next(iter(best)), back)); new = {o: i for i, o in enumerate(keep)}
    return [nodes[i] for i in keep], [(new[a], new[b], v) for a, b, v in edges if a in new and b in new]


def write(file, nodes, edges):
    features = [dict(type='Feature', properties=dict(id=i, frame='map'), geometry=dict(type='Point', coordinates=p)) for i, p in enumerate(nodes)]
    features += [dict(type='Feature', properties=dict(id=len(nodes) + i, startid=a, endid=b, overridable=True), geometry=dict(type='MultiLineString', coordinates=[[nodes[a], nodes[b]]])) for i, (a, b, v) in enumerate(edges)]
    Path(file).write_text(json.dumps(dict(type='FeatureCollection', name='lanes', credit='© OpenStreetMap contributors (ODbL)', features=features))); print(f'{len(nodes)} nodes, {len(edges)} edges')


if __name__ == '__main__': write(sys.argv[1], *alive(*graph(Town(src / 'yipeng_city/data'), list(map(float, sys.argv[2:6])) or None)))
