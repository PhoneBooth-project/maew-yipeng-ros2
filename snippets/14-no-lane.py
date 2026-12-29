import json, math
g = json.load(open('/nav/maps/oldtown/lanes.geojson'))
nodes = [f['geometry']['coordinates'] for f in g['features'] if f['geometry']['type'] == 'Point']
places = json.load(open('/nav/maps/oldtown/places.json'))
spots = {'start on the square': (806.0, -60.5), 'kerb at Tha Phae Gate': places['thaphae']['kerb'],
         'kerb at the market': places['somphet']['kerb'], 'kerb at the Three Kings': places['threekings']['kerb']}
for name, p in spots.items():
    d = min(math.hypot(a - p[0], b - p[1]) for a, b in nodes)
    print(f'{name:26} nearest node of a lane: {d:6.1f} m')
