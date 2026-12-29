import sys; sys.path[:0] = ['/nav'] + [f'/ws/src/yipeng_{p}' for p in ('city', 'traffic')]
import lanes
from yipeng_city.town import Town
nodes, edges = lanes.graph(Town('/ws/src/yipeng_city/data'), [150, -90, 850, 400])
kept, roads = lanes.alive(nodes, edges)
print(f'a box cut out of the town:  {len(nodes)} nodes, {len(edges)} edges')
print(f'after alive():              {len(kept)} nodes, {len(roads)} edges')
out = {a for a, b, _ in edges}
print(f'nodes with no way out of them at all: {sum(i not in out for i in range(len(nodes)))}')
