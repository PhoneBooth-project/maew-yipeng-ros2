"""python3 nav/bend.py <survey judge.csv> <map folder> <out folder> [x0 y0 x1 y1]   brings the true town onto a map that is a little bent.
A map somebody drew by driving is never quite where the town is. One survey ride says where every spot of the street lies on that map (GPS there, localisation here); lanes,
water and kerbs are moved like the spots of the ride next to them. Writes lanes.geojson, keepout.pgm/yaml, places.json. Needs numpy, no ROS."""
import csv, json, math, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lanes
from yipeng_city.town import Town


class Bend:
    def __init__(self, rows, near=6, every=2.):
        a = np.asarray(rows, float); keep = [0]
        for i in range(1, len(a)):
            if math.hypot(*(a[i, 1:3] - a[keep[-1], 1:3])) >= every: keep.append(i)
        self.a, self.near = a[keep], near

    def __call__(self, x, y, yaw=0.):
        """Where the true spot x, y lies on the map. A mean of the nearest spots of the ride, the nearer the heavier."""
        a = self.a; d = np.hypot(a[:, 1] - x, a[:, 2] - y); k = np.argsort(d)[:self.near]; w = 1 / (d[k] + 1.); w /= w.sum()
        turn = float((w * np.array([math.remainder(v, 2 * math.pi) for v in a[k, 6] - a[k, 3]])).sum()); c, s = math.cos(turn), math.sin(turn); dx, dy = x - a[k, 1], y - a[k, 2]
        return float((w * (a[k, 4] + c * dx - s * dy)).sum()), float((w * (a[k, 5] + s * dx + c * dy)).sum()), math.remainder(yaw + turn, 2 * math.pi)


if __name__ == '__main__':
    survey, folder, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); box = list(map(float, sys.argv[4:8])) or None; out.mkdir(parents=True, exist_ok=True)
    town = Town(lanes.src / 'yipeng_city/data'); bend = Bend([list(map(float, r)) for r in list(csv.reader(open(survey)))[1:]]); near = lambda x, y: np.hypot(bend.a[:, 1] - x, bend.a[:, 2] - y).min()
    nodes, edges = lanes.alive(*lanes.graph(town, box, only=lambda p: near(*p) < 60)); lanes.write(out / 'lanes.geojson', [tuple(round(v, 2) for v in bend(*p)[:2]) for p in nodes], edges)
    rings = [[v for p in np.asarray(r, float).reshape(-1, 2) for v in bend(*p)[:2]] for r in town.read('water.json')['rings']]; (out / 'water.json').write_text(json.dumps(dict(credit='© OpenStreetMap contributors (ODbL)', rings=rings)))
    subprocess.run([sys.executable, str(Path(__file__).with_name('keepout.py')), str(folder / 'map.yaml'), str(out / 'keepout'), '.3', str(out / 'water.json')], check=True)
    places = {k: dict(kerb=[round(v, 3) for v in bend(*p['kerb'])], off=round(math.hypot(*(np.array(bend(*p['kerb'])[:2]) - p['kerb'][:2])), 2)) for k, p in town.places.items() if p.get('kerb') and near(*p['kerb'][:2]) < 15}
    (out / 'places.json').write_text(json.dumps(places, indent=1)); print(', '.join(f"{k} moves {v['off']} m" for k, v in places.items()))
