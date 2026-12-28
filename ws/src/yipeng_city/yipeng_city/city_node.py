"""The town: map, ground, houses, names, traffic lights, and the lanterns of the Yi Peng night.

/map (nav_msgs/OccupancyGrid, kept) · /city/ground, /city/houses, /city/places (visualization_msgs/MarkerArray, kept)
/traffic_lights (yipeng_msgs/TrafficLightArray, 5 a second) · /city/lights, /city/lanterns (MarkerArray)"""
import math
import numpy as np, rclpy
from geometry_msgs.msg import Point
from nav_msgs.msg import OccupancyGrid
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker, MarkerArray
from yipeng_msgs.msg import TrafficLight, TrafficLightArray
from .marks import KEPT, hexa, marker, pose
from .town import Town, light

GROUND = dict(block=0x1b2130, yard=0x222838, grass=0x1d3328, temple=0x4a3f2a, court=0x26443a, parking=0x2a3040, path=0x3a3a40, alley=0x343845, concrete=0x3a3f4c, plaza=0x5a4a38, walk=0x4b4f5c, asphalt=0x2c313d, water=0x12406a)
WALLS, ROOFS, GOLD = [0xb98d62, 0xa8835f, 0xc79f74, 0x94765a], [0x6e3f35, 0x7a4a3a, 0x5d3a38, 0x54434a], (0xe0a840, 0xb98222)
SHOWN = {0: 0xff3022, 1: 0xffb228, 2: 0x28e676}


def dark(h, k): return sum(min(255, int((h >> s & 255) * k)) << s for s in (16, 8, 0))


def house_triangles(houses):
    """{colour: triangles}. The light is painted on: four tones after the way a wall looks."""
    import collections
    out = collections.defaultdict(list)
    for i, (h, flag, ring) in enumerate(houses):
        p = np.asarray(ring).reshape(-1, 2); k = (i * 2654435761 >> 8) % 4
        area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        if area < 0: p = p[::-1]
        wall, roof = (GOLD[0], GOLD[1]) if flag & 1 else (WALLS[k], ROOFS[(k + i // 7) % 4])
        for a, b in zip(p, np.roll(p, -1, 0)):
            d = b - a; tone = (.62, .8, 1., .72)[int((math.atan2(d[1], d[0]) + math.pi) / (math.pi / 2) + .5) % 4]
            q = [(*a, 0), (*b, 0), (*b, h), (*a, 0), (*b, h), (*a, h)]
            out[dark(wall, tone)] += q
        for t in ears(p): out[roof] += [(*p[j], h) for j in t]
    return out


def ears(p):
    """Triangles of a simple outline that runs against the clock."""
    left, out = list(range(len(p))), []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 3:
        for j in range(len(left)):
            a, b, c = left[j - 1], left[j], left[(j + 1) % len(left)]
            if cross(p[a], p[b], p[c]) <= 0: continue
            if any(k not in (a, b, c) and cross(p[a], p[b], p[k]) >= 0 and cross(p[b], p[c], p[k]) >= 0 and cross(p[c], p[a], p[k]) >= 0 for k in left): continue
            out.append((a, b, c)); del left[j]; break
        else: return out
    return out + [tuple(left)]


class City(Node):
    def __init__(self):
        super().__init__('city')
        self.town = Town(self.declare_parameter('data', '').value or None)
        self.lanterns_n = self.declare_parameter('lanterns', 160).value
        T = Marker.TRIANGLE_LIST
        self.once('/map', OccupancyGrid, self.grid())
        ground = [marker('ground', i, T, hexa(GROUND[k]), points=np.dstack([t, np.full(t.shape[:2], .01 * i)])) for i, (k, t) in enumerate((k, self.town.ground[k]) for k in GROUND)]
        self.once('/city/ground', MarkerArray, MarkerArray(markers=ground))
        houses = [marker('houses', i, T, hexa(c), points=t) for i, (c, t) in enumerate(house_triangles(self.town.town['houses']).items())]
        solids = house_triangles([[s['top'], 0, s['ring']] for s in self.town.town['solids']])
        brick = [marker('walls', i, T, hexa(dark(0xb0583a, .6 + .1 * (i % 5))), points=t) for i, t in enumerate(solids.values())]
        t = np.array(self.town.town['trees']); l = np.array(self.town.town['lamps']); k = np.random.default_rng(5).uniform(0, 1, len(t)); up = lambda p, z: np.column_stack([p, np.full(len(p), z) if np.isscalar(z) else z])
        green = [marker('trees', 0, Marker.CUBE_LIST, hexa(0x4a3528), (.4, .4, 3.6), points=up(t, 1.8))] + [marker('trees', 1 + i, Marker.SPHERE_LIST, hexa(c), (w, w, h), points=up(t[(k * 3).astype(int) == i], z)) for i, (c, w, h, z) in enumerate(((0x1f4a33, 4.2, 4.4, 5.), (0x2a5a38, 5., 4.6, 5.6), (0x24503f, 3.6, 5.2, 5.4)))]
        posts = [marker('lamps', 0, Marker.CUBE_LIST, hexa(0x20242c), (.14, .14, 5.), points=up(l, 2.5)), marker('lamps', 1, Marker.SPHERE_LIST, hexa(0xffe2a0), (.5, .5, .5), points=up(l, 5.1))]
        self.once('/city/houses', MarkerArray, MarkerArray(markers=houses + brick + green + posts))
        names = [marker('places', i, Marker.TEXT_VIEW_FACING, hexa(0xfff2d0), (0, 0, 9), pose(*p['at'], z=22), text=p['en']) for i, p in enumerate(self.town.places.values())]
        self.once('/city/places', MarkerArray, MarkerArray(markers=names))
        self.lights = self.create_publisher(TrafficLightArray, '/traffic_lights', 10)
        self.lamps = self.create_publisher(MarkerArray, '/city/lights', 10)
        self.sky = self.create_publisher(MarkerArray, '/city/lanterns', 1)
        self.create_timer(.2, self.shine); self.create_timer(.25, self.rise)
        rng = np.random.default_rng(12); n = self.lanterns_n
        self.lantern = np.stack([rng.uniform(560, 1000, n), rng.uniform(-330, 210, n), rng.uniform(0, 1, n), rng.uniform(.6, 1.4, n)], 1)
        self.get_logger().info(f'{len(self.town.town["houses"])} houses, {len(self.town.places)} places, {len(self.town.roads["signals"])} traffic lights')

    def once(self, topic, kind, message):
        p = self.create_publisher(kind, topic, KEPT); p.publish(message)

    def grid(self):
        m, g = np.load(self.town.dir / 'map.npz'), OccupancyGrid()
        g.header.frame_id = 'map'; g.header.stamp = self.get_clock().now().to_msg()
        g.info.resolution = float(m['resolution']); g.info.height, g.info.width = m['cells'].shape
        g.info.origin = pose(*m['origin'], z=-.05)
        import array; g.data = array.array('b', m['cells'].tobytes())
        return g

    def shine(self):
        now = self.get_clock().now(); t = now.nanoseconds / 1e9; r = self.town.roads
        out, seen, marks = TrafficLightArray(), set(), []
        out.header.frame_id = 'map'; out.header.stamp = now.to_msg()
        for signal, crossing, axis in r['lights']:
            if (signal, axis) in seen: continue
            seen.add((signal, axis)); x, y, _ = r['signals'][signal]
            state, left = light(t, crossing, axis, r['crossings'][crossing] == 1)
            out.lights.append(TrafficLight(id=signal, crossing=crossing, axis=axis, state=state, remaining=left, position=Point(x=x, y=y, z=5.)))
            dx, dy = (3.2, 0) if axis == 0 else (0, 3.2)   # one ball for each direction, on the side one comes from
            for k, s in enumerate((-1, 1)): marks.append(marker('lights', signal * 4 + axis * 2 + k, Marker.SPHERE, hexa(SHOWN[state]), (.75, .75, .75), pose(x + s * dx, y + s * dy, z=5)))
        self.lights.publish(out); self.lamps.publish(MarkerArray(markers=marks))

    def rise(self):
        if not self.lanterns_n: return
        t = self.get_clock().now().nanoseconds / 1e9; x, y, phase, pace = self.lantern.T
        k = (phase + t * pace / 150) % 1; z = 4 + 170 * k
        p = np.stack([x + 26 * k + 3 * np.sin(t * .2 + phase * 40), y + 14 * k + 3 * np.cos(t * .17 + phase * 60), z], 1)
        m = marker('lanterns', 0, Marker.SPHERE_LIST, hexa(0xffb347), (1.5, 1.5, 2.), points=p)
        m.colors = [ColorRGBA(r=1., g=.62 + .2 * f, b=.22 + .2 * f, a=float(min(1, 6 * (1 - q)))) for f, q in zip(np.sin(t * 3 + phase * 50), k)]
        self.sky.publish(MarkerArray(markers=[m]))


def main():
    rclpy.init(); node = City()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
