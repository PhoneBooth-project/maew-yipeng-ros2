"""The places of FloodBoy and DustBoy: city/places.json of the web game -> data/stations.json of yipeng_stations, in ROS axes. Runs on the Mac, once; the result is committed.

  python3 -I ψ/lab/ros2/tools/make_stations.py <folder `world` of the web game>

Axes as in make_data.py: web x east, y up, z SOUTH -> ROS x east, y NORTH = -z, z up = y. Places only: no measured value is read, here or in the node.
"""
import json, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'ws/src/yipeng_stations/data/stations.json'
KINDS = dict(flood=('water_level', 'm'), dust=('pm2_5', 'ug/m3'))


def main(web):
    read = lambda name: json.loads((Path(web) / 'city' / name).read_text())
    x0, z0, x1, z1 = read('oldtown.json')['box']; list_ = []   # what lies in this box is drawn in the ROS world
    for p in read('places.json')['places']:
        if p['kind'] not in KINDS: continue
        (x, z), (quantity, unit) = p['at'], KINDS[p['kind']]
        list_.append(dict(id=p['id'], n=p['n'], en=p['en'], kind=p['kind'], quantity=quantity, unit=unit, at=[float(x), -float(z)], high=float(p['high']), inside=x0 <= x <= x1 and z0 <= z <= z1))
    if len(list_) != 9: raise ValueError(f'nine stations were expected, not {len(list_)}')
    head = dict(
        credit='© OpenStreetMap contributors (ODbL)',
        about='Stations of the Climate Change Data Center (CCDC), Chiang Mai University, https://www.cmuccdc.org/ . FloodBoy: spots of its public list, moved by up to three metres. '
              'DustBoy: about where they are, not exactly. CCDC did not make, check or endorse this.',
        values='SIMULATED: only the places are real. Every value that the topics show is invented; none of a real station is in here or ever comes in.',
        frame='map: x east, y north, metres; origin 18.7883 N 98.9859 E', inside='true: within the drawn old town, false: outside, on empty ground')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    lines = ',\n'.join(json.dumps(s, ensure_ascii=False) for s in list_)
    OUT.write_text(json.dumps(head, ensure_ascii=False, indent=0)[:-2] + ',\n"stations": [\n' + lines + '\n]\n}\n'); json.loads(OUT.read_text())
    for s in list_: print(f"{s['id']:16} {s['at'][0]:8.1f} {s['at'][1]:8.1f}  {'inside' if s['inside'] else 'outside'}")


if __name__ == '__main__': main(*sys.argv[1:])
