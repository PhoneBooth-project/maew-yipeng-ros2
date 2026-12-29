import json
g = json.load(open('/nav/maps/oldtown/lanes.geojson'))
nodes = [f for f in g['features'] if f['geometry']['type'] == 'Point']
edges = [f for f in g['features'] if f['geometry']['type'] != 'Point']
print(g['credit'])
print(f'{len(nodes)} nodes, {len(edges)} edges')
for f in (nodes[0], edges[0]):
    print('properties', f['properties'])
    print('geometry  ', f['geometry'])
back = {(e['properties']['startid'], e['properties']['endid']) for e in edges}
print('edges that may also be driven the other way:', sum((b, a) in back for a, b in back))
