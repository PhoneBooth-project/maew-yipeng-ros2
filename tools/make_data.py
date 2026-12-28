"""Town data of the web game and the Roblox version -> data/ of yipeng_city, in ROS axes. Runs on the Mac, once; the results are committed.

  YIPENG_WEB=<folder `world` of the web game> YIPENG_ROBLOX=<folder of the Roblox version> make data

THE ONE PLACE WHERE AXES CHANGE (REP 103, frame `map`): web x east, y up, z SOUTH  ->  ROS x east, y NORTH = -z, z up = y.
Yaw: web 0 looks south and grows towards east; ROS 0 looks east and grows towards north:  yaw_ros = yaw_web - pi/2.
Origin: the middle of the old town, 18.7883 N 98.9859 E. Metres and radians everywhere.
"""
import json, math, os, shutil, struct, sys
from pathlib import Path
import numpy as np
import mapbox_earcut as earcut
from shapely.geometry import Polygon, MultiPoint, box as Box
from shapely.ops import unary_union

WEB, ROBLOX = (Path(os.environ.get(k) or sys.exit(f'{k} is not set: see the first lines of this file')) for k in ('YIPENG_WEB', 'YIPENG_ROBLOX'))
OUT = Path(__file__).resolve().parent.parent / 'ws/src/yipeng_city/data'
STUD = 0.28
read = lambda p: json.loads(Path(p).read_text())
def enu(p): return (p[0], -p[1])
def yaw(a): return math.remainder(a - math.pi / 2, 2 * math.pi)
r2 = lambda v: round(float(v), 2)
def put(name, data): (OUT / name).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')


def houses(path):
    """buildings.bin: 'CMB1', count, corners, then for each house: first corner, number of corners, height, steps (city/src/buildings.js)."""
    b = path.read_bytes(); n = struct.unpack_from('<I', b, 4)[0]; at = 12
    if b[:4] != b'CMB1': raise ValueError('not a building file')
    def whole():
        nonlocal at
        v = s = 0
        while True:
            c = b[at]; at += 1; v |= (c & 127) << s; s += 7
            if c < 128: return v
    def signed():
        v = whole(); return -((v + 1) // 2) if v & 1 else v // 2
    fx = fz = 0
    for _ in range(n):
        fx += signed(); fz += signed(); x, z = fx, fz; m, h = whole(), whole(); ring = [(x / 10, z / 10)]
        for _ in range(m - 1): x += signed(); z += signed(); ring.append((x / 10, z / 10))
        yield ring, (h >> 2) / 10, h & 3


def glb(path):
    b = path.read_bytes(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); blob = b[28 + n:]
    kinds = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; sizes = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)
    def get(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = np.dtype(kinds[a['componentType']]); k = sizes[a['type']]
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0); step = v.get('byteStride', t.itemsize * k)
        raw = np.lib.stride_tricks.as_strided(np.frombuffer(blob, np.uint8, offset=start, count=(a['count'] - 1) * step + t.itemsize * k), (a['count'], t.itemsize * k), (step, 1))
        out = np.frombuffer(raw.tobytes(), t).reshape(a['count'], k)
        return out / np.iinfo(t).max if a.get('normalized') else out
    def matrix(nd):
        if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
        x, y, z, w = nd.get('rotation', [0, 0, 0, 1]); m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(nd.get('scale', [1, 1, 1]))
        m[:3, 3] = nd.get('translation', [0, 0, 0]); return m
    def walk(i, up):
        nd = g['nodes'][i]; m = up @ matrix(nd)
        if 'mesh' in nd:
            for p in g['meshes'][nd['mesh']]['primitives']:
                v = get(p['attributes']['POSITION']).astype(float); v = v @ m[:3, :3].T + m[:3, 3]
                idx = get(p['indices']).reshape(-1, 3).astype(int) if 'indices' in p else np.arange(len(v)).reshape(-1, 3)
                yield nd.get('name', ''), v, idx, (get(p['attributes']['COLOR_0']) if 'COLOR_0' in p['attributes'] else None)
        for c in nd.get('children', []): yield from walk(c, m)
    for i in g['scenes'][g.get('scene', 0)]['nodes']: yield from walk(i, np.eye(4))


def band(tri, lo, hi):
    """The part of a triangle between two heights, seen from above."""
    pts = [tuple(p) for p in tri]
    for level, keep in ((lo, 1), (hi, -1)):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            da, db = keep * (a[1] - level), keep * (b[1] - level)
            if da >= 0: out.append(a)
            if da * db < 0: t = da / (da - db); out.append(tuple(a[k] + (b[k] - a[k]) * t for k in range(3)))
        pts = out
        if not pts: return None
    return [(p[0], p[2]) for p in pts]


def triangles(poly):
    """A polygon with holes as triangles, (n, 3, 2)."""
    rings = [np.array(r.coords)[:-1, :2] for r in (poly.exterior, *poly.interiors)]
    v = np.concatenate(rings); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    t = v[earcut.triangulate_float64(v, ends)].reshape(-1, 3, 2)
    area = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) if False else (t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 1, 1] - t[:, 0, 1]) * (t[:, 2, 0] - t[:, 0, 0])
    t[area < 0] = t[area < 0][:, ::-1]   # all face up
    return t
def parts(g): return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .01]
def ring(poly): return [r2(v) for p in list(poly.exterior.coords)[:-1] for v in p]
def corners(flat, at=0):
    x, z = flat[at], flat[at + 1]; out = [(x / 100, z / 100)]
    for i in range(at + 2, len(flat), 2): x += flat[i]; z += flat[i + 1]; out.append((x / 100, z / 100))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    old, city, world = read(WEB / 'city/oldtown.json'), read(WEB / 'city/city.json'), read(WEB / 'world.json')
    x0, z0, x1, z1 = old['box']; inside = lambda x, z: x0 <= x <= x1 and z0 <= z <= z1
    # ---------- modelled places bring their own walls; the houses of the map that stand in their ground go (game: ownFloor, insideCut)
    own, solids = [], []
    for name, w in world.items():
        ax, az = w['at']
        if not inside(ax, az): continue
        own += [(ax + a, az + b, ax + c, az + d) for a, b, c, d in w.get('own', [w['cut']])]
        count = 0
        for label, v, idx, _ in glb(WEB / w['glb']):
            if not label.startswith('COL_WALL'): continue
            v = v + [ax, 0, az]; pieces = []
            for t in v[idx]:
                p = band(t, .2, 2.0)   # what a tuk-tuk (2.03 m) and its scanner meet; an arch above it is no wall
                if p:
                    q = MultiPoint(p).convex_hull.buffer(.02, 2)
                    if q.area > 0: pieces.append(q)
            for p in parts(unary_union(pieces)):
                p = Polygon(p.exterior).simplify(.02)
                solids.append(dict(kind=name, top=r2(min(8, v[:, 1].max())), ring=ring(Polygon([enu(q) for q in p.exterior.coords])))); count += 1
        print(f'{name}: {count} walls')
    taken = lambda x, z: any(a <= x <= c and b <= z <= d for a, b, c, d in own)
    for h, *line in old['walls']:
        for p in parts(Polygon(corners(line)).buffer(0)): solids.append(dict(kind='townwall', top=r2(h / 100 + .4), ring=ring(Polygon([enu(q) for q in p.exterior.coords]))))
    list_, dropped = [], 0
    for line, h, flag in houses(WEB / 'city/buildings.bin'):
        xs, zs = [p[0] for p in line], [p[1] for p in line]; mx, mz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
        if not inside(mx, mz): continue
        if taken(mx, mz): dropped += 1; continue
        for p in parts(Polygon(line).buffer(0)): list_.append([r2(h), flag, ring(Polygon([enu(q) for q in p.exterior.coords]))])
    trees = [[r2(v) for v in enu(p)] for p in old['trees'] if not taken(*p)]
    lamps = [[r2(v) for v in enu(p)] for p in old['lamps'] if not taken(*p)]
    credit = '© OpenStreetMap contributors (ODbL), Overture Maps Foundation, Google Open Buildings'
    put('town.json', dict(credit=credit, frame='map: x east, y north, metres; origin 18.7883 N 98.9859 E', box=[x0, -z1, x1, -z0], houses=list_, solids=solids, trees=trees, lamps=lamps))
    print(f'{len(list_)} houses ({dropped} gave way to modelled places), {len(solids)} other walls, {len(trees)} trees, {len(lamps)} lamps')

    # ---------- the ground, as triangles by kind
    town, ground = Box(x0, z0, x1, z1), {}
    for _, _, tile in old['tiles']:
        for k, *rings in tile:
            rings = [corners(r) for r in rings]
            for p in parts(Polygon(rings[0], [r for r in rings[1:] if len(r) > 2]).buffer(0)): ground.setdefault(old['kinds'][k], []).append(p)
    for name, w in world.items():
        for f in w.get('floor', []):
            if inside(*w['at']): ground.setdefault('plaza', []).append(Polygon([(w['at'][0] + a, w['at'][1] + b) for a, b in f]))
    water = [p for r in city['water'] if len(r) > 2 for p in parts(Polygon(r).buffer(0).intersection(town))]
    # the roads cross the moat on dams and bridges: there is no water where one drives
    from shapely.geometry import LineString
    dry = unary_union([LineString(r['p']).buffer((r.get('w') or 5.8) / 2 + 1.6) for r in city['roads'] if len(r['p']) > 1 and any(inside(*p) for p in r['p'])] + [p.buffer(.8) for p in ground['asphalt']])
    water = [q for p in water for q in parts(p.difference(dry)) if q.area > 4]
    ground['water'] = water
    # ---------- the map a robot reads: 0 street, 30 to 60 what one may also drive or walk on, 100 house, wall or water, half a metre a cell
    from PIL import Image, ImageDraw
    res = .5; w, h = round((x1 - x0) / res), round((z1 - z0) / res); sheet = Image.new('L', (w, h), 60); draw = ImageDraw.Draw(sheet)
    def fill(ps, v):
        for p in ps:
            draw.polygon([((x - x0) / res, (z - z0) / res) for x, z in p.exterior.coords], fill=v)
    for kinds, v in ((('grass', 'temple', 'block', 'yard'), 60), (('walk', 'path', 'plaza', 'parking', 'court', 'concrete'), 30), (('alley',), 10)):
        for k in kinds: fill(ground.get(k, []), v)
    for s in read(WEB / 'city/city.json')['roads']: draw.line([((x - x0) / res, (z - z0) / res) for x, z in s['p']], fill=0, width=max(1, round((s.get('w') or 5.8) / res)))
    fill(ground['asphalt'], 0); fill(water, 100)
    for q in [h[2] for h in list_] + [s['ring'] for s in solids]:
        draw.polygon([((x - x0) / res, (-y - z0) / res) for x, y in zip(q[::2], q[1::2])], fill=100)
    cells = np.asarray(sheet, np.int8)[::-1]
    np.savez_compressed(OUT / 'map.npz', cells=cells, resolution=res, origin=[x0, -z1]); print('map', cells.shape)
    def flat(ps): t = np.concatenate([triangles(p) for p in ps]); t = t[:, ::-1].copy(); t[..., 1] *= -1; return t.astype(np.float32)
    np.savez_compressed(OUT / 'ground.npz', **{k: flat(v) for k, v in ground.items()})
    put('water.json', dict(credit=credit, rings=[ring(Polygon([enu(q) for q in p.exterior.coords])) for p in water]))
    print('ground', {k: len(v) for k, v in ground.items()})

    # ---------- streets: Roblox's data/roads.json (decimetres, z south) in metres and ROS axes
    roads = read(ROBLOX / 'data/roads.json'); n = roads['nodes']; b = roads['box']
    roads.update(unit='m', frame='map: x east, y north', box=[b[0] / 10, -b[3] / 10, b[2] / 10, -b[1] / 10], nodes=[v for i in range(0, len(n), 2) for v in (n[i] / 10, -n[i + 1] / 10)],
                 signals=[[x / 10, -z / 10, c] for x, z, c in roads['signals']], zebras=[[x / 10, -z / 10, round(yaw(a / 1000), 3), w / 10, d / 10] for x, z, a, w, d in roads['zebras']],
                 streets=[[*s[:4], s[4] / 10, s[5], s[6] / 10, s[7] / 10, *s[8:]] for s in roads['streets']])
    put('roads.json', roads)
    # lamps and trees that would stand in a lane or a bend (the map gives the middle of the road, or the corner was cut) are left out
    for q in ('city', 'traffic'): sys.path.insert(0, str(OUT.parent.parent / f'yipeng_{q}'))
    from yipeng_traffic.sim import Traffic
    net = Traffic(roads, {}, 0); lines = np.concatenate([t.p for t in net.lanes] + [q.p for t in net.lanes for q in t.turns]); clear = lambda p: np.hypot(*(lines - p).T).min() > 1.45
    town_ = json.loads((OUT / 'town.json').read_text()); n0 = len(town_['lamps']), len(town_['trees'])
    for k in ('lamps', 'trees'): town_[k] = [p for p in town_[k] if clear(p)]
    put('town.json', town_); print('left out because they stand in a lane:', n0[0] - len(town_['lamps']), 'lamps,', n0[1] - len(town_['trees']), 'trees')
    # ---------- places
    keep = []
    for p in read(WEB / 'city/places.json')['places']:
        if not inside(*p['at']): continue
        q = dict(id=p['id'], n=p['n'], en=p['en'], kind=p['kind'], at=[r2(v) for v in enu(p['at'])])
        if p.get('door'): q['door'] = [r2(v) for v in enu(p['door'])]
        if p.get('kerb'): q['kerb'] = [*(r2(v) for v in enu(p['kerb'])), round(yaw(p['kerb'][2]), 3)]
        keep.append(q)
    put('places.json', dict(credit='© OpenStreetMap contributors (ODbL)', places=keep)); print(len(keep), 'places')

    # ---------- vehicles: front -z in studs -> base_link: x ahead, y left, z up, metres, origin on the ground in the middle.
    # The PLACES of the parts have their front at -z, the MESHES still at +z (vehicles.mjs: Roblox's importer turns them): each mesh is turned half around first.
    size, layout = read(ROBLOX / 'data/vehicles.json'), read(ROBLOX / 'build/layout/vehicles.json'); shift = {}
    for kind, l in layout.items():
        for p in l['pieces']: shift[p['m']] = (kind, p['part'], np.array(p['p'], float))
    turn = lambda v: np.stack([-v[..., 2], -v[..., 0], v[..., 1]], -1) * STUD
    mesh, axle = {}, {}
    for kind, part, mid in shift.values():   # where the axles are: the foremost and the hindmost (a truck has two behind: they turn around the middle of both)
        if part.startswith('Wheel'): axle.setdefault(kind, {}).setdefault('Front' if mid[2] < 0 else 'Rear', []).append(mid[2])
    axle = {k: {p: float(np.mean(v)) for p, v in a.items()} for k, a in axle.items()}
    for name, v, idx, colour in glb(ROBLOX / 'build/kit/vehicles-1.glb'):
        kind, part, mid = shift[name]; wheel = part.startswith('Wheel'); v = v * (-1, 1, -1)
        if wheel and kind != 'tuktuk': part = 'Front' if mid[2] < 0 else 'Rear'; v = v + (mid[0], 0, mid[2] - axle[kind][part])   # an axle turns as one, around its own middle
        elif not wheel: v = v + mid
        t = turn(v)[idx]; c = colour[idx][..., :3].mean(1)
        a, b = mesh.setdefault((kind, part), ([], [])); a.append(t); b.append(c)
    np.savez_compressed(OUT / 'vehicles.npz', **{f'{k}/{p}/{w}': np.concatenate(v[i]).astype(np.float32) for (k, p), v in mesh.items() for i, w in enumerate(('tri', 'rgb'))})
    put('vehicles.json', {k: dict(long=r2(s['long'] * STUD), wide=r2(s['wide'] * STUD), high=r2(s['high'] * STUD), paints=s['paints'],
        axles={p: round(-z * STUD, 3) for p, z in axle[k].items()}, lamps=[[round(float(v), 3) for v in turn(np.array(q, float))] for q in s['lamps']], tails=[[round(float(v), 3) for v in turn(np.array(q, float))] for q in s['tails']], wheels=[dict(n=w['n'], p=[round(float(v), 3) for v in turn(np.array(w['p'], float))], r=round(w['r'] * STUD, 3), steer=w['steer']) for w in s['wheels']]) for k, s in size.items()})
    print('vehicles', {f'{k}/{p}': sum(map(len, v[0])) for (k, p), v in mesh.items()})
    shutil.copy(WEB / 'city/NOTICE.md', OUT / 'NOTICE.md')
    for f in sorted(OUT.iterdir()): print(f'{f.stat().st_size / 1000:8.0f} kB {f.name}')


if __name__ == '__main__': main()
