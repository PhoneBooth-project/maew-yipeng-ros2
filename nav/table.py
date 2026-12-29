"""python3 nav/table.py [maps|rides] [name ...]   the measured runs of the book, out of nav/results/runs.json; the rides themselves lie beside it as <name>.csv, one line every half second:
t, true x y yaw, believed x y yaw, wheels alone x y yaw. No ROS, no numpy."""
import json, sys
from pathlib import Path
runs = json.loads((Path(__file__).parent / 'results/runs.json').read_text()); what = sys.argv[1] if len(sys.argv) > 1 else 'rides'; names = sys.argv[2:]
if what == 'maps':
    print(f"{'map':<16}{'metres':>7}{'rms':>8}{'worst':>8}{'end':>8}{'wheels alone, end':>20}")
    for n, r in runs['maps'].items():
        if not names or n in names: print(f"{n:<16}{r['way']:7.0f}{r['believed']['rms']:8.1f}{r['believed']['most']:8.1f}{r['believed']['end']:8.1f}{r['wheels']['end']:20.1f}")
else:
    print(f"{'run':<10}{'ride':<18}{'arrived':<9}{'m':>6}{'s':>5}{'off m':>8}{'turned':>8}{'touched':>9}{'room m':>8}{'recoveries':>12}")
    for n, r in runs['rides'].items():
        if names and n not in names: continue
        for q in r: print(f"{n:<10}{q['ride']:<18}{'yes' if q['arrived'] else 'NO':<9}{q['metres']:6.0f}{q['seconds']:5.0f}{q['off']:8.1f}{q['turned']:8.0f}{q['contacts']:9d}{q['least_room']:8.2f}{q.get('recoveries', 0):12d}")
