"""The ROS side of web/check.sh: in place of the town a few vehicles whose places follow from the clock of the web server alone, and somebody who measures.

Out: /tuktuk/vehicle, /traffic/vehicles (20 a second)   In: /web/vehicles, /web/players
web/rider.js knows the same courses and the same clock. So each side can say how far what arrives is from where it should be."""
import asyncio, json, math, os, sys, time
from contextlib import suppress
from pathlib import Path
import rclpy
from geometry_msgs.msg import Vector3
from rclpy.experimental import AsyncNode
from visualization_msgs.msg import MarkerArray
from websockets.asyncio.client import connect
from yipeng_bridge import wire
from yipeng_city.marks import heading, pose
from yipeng_msgs.msg import Vehicle, VehicleArray

GATE = 776.7, -59.5
KINDS = 'tuktuk', 'scooter', 'songthaew', 'car', 'bus', 'truck'


# ---------- the courses: circles with (middle, radius, angle at the second t, how fast it grows); the same lines are in web/rider.js
def around(t, at, r, a, w): s = 1 if w > 0 else -1; return at[0] + r * math.cos(a), at[1] + r * math.sin(a), math.remainder(a + s * math.pi / 2, 2 * math.pi), r * abs(w)
def tuktuk(t): return around(t, GATE, 25, .3 * t + .2 * math.sin(.8 * t), .3 + .16 * math.cos(.8 * t))
def rider(t): return around(t, (800, -20), 18, -.4 * t - .2 * math.sin(.9 * t), -.4 - .18 * math.cos(.9 * t))
def car(i, t): r = 40 + 12 * i; return around(t, GATE, r, i * 2.4 + 8 / r * t, 8 / r)
LEAVES = 3, 12.   # this one is gone from this second on


class Fake(AsyncNode):
    def __init__(self, url, room):
        super().__init__('fake')
        self.url, self.room, self.skew, self.rows, self.worst, self.seen, self.walkers, self.last = url, room, None, [], [0., 0., 0.], 0, set(), 0
        self.a, self.b = self.create_publisher(VehicleArray, '/tuktuk/vehicle', 10), self.create_publisher(VehicleArray, '/traffic/vehicles', 10)
        self.create_subscription(VehicleArray, '/web/vehicles', self.measure, 10); self.create_subscription(MarkerArray, '/web/players', self.names, 10); self.create_timer(.05, self.drive)

    async def clock(self):
        """What the clock of the server shows, from here."""
        while True:
            with suppress(Exception):
                async with connect(self.url, origin=self.url.replace('ws', 'http', 1), compression=None, proxy=None) as ws:
                    await ws.send(wire.hello('นาฬิกา' + ' · ROS', 0, self.room)); best = []
                    while True:
                        t = time.time(); await ws.send(wire.ping(0))
                        while wire.server(b := await ws.recv())[0] != 'pong': pass
                        n = time.time(); best = best[-19:] + [(n - t, wire.server(b)[1]['serverMs'] / 1000 - (n + t) / 2)]; self.skew = min(best)[1]
                        await asyncio.sleep(.05 if len(best) < 20 else .5)
            self.skew = None; await asyncio.sleep(.3)

    def drive(self):
        now = self.get_clock().now(); t = now.nanoseconds / 1e9 + (self.skew or 0)
        def put(out, list_):
            m = VehicleArray(); m.header.frame_id = 'map'; m.header.stamp = now.to_msg()
            for id, kind, (x, y, yaw, v) in list_: m.vehicles.append(Vehicle(source='traffic', id=id, kind=kind, pose=pose(x, y, yaw), speed=v, size=Vector3(x=3., y=1.5, z=2.)))
            out.publish(m)
        put(self.a, [(0, 'tuktuk', tuktuk(t))]); put(self.b, [(i, KINDS[i % 6], car(i, t)) for i in range(30) if self.skew is None or i != LEAVES[0] or t < LEAVES[1]])

    def measure(self, m):
        if self.skew is None: return
        t = m.header.stamp.sec + m.header.stamp.nanosec / 1e9 + self.skew
        for v in m.vehicles:
            if v.name != 'น้องส้ม' or t < 1: continue
            self.seen = self.seen + 1 if 0 < t - self.last < 1 else 0; self.last = t   # the first second after it came is not counted: a line needs points
            if self.seen < 15: continue
            x, y, yaw, speed = rider(t); p = v.pose.position
            off = math.hypot(p.x - x, p.y - y), abs(math.degrees(math.remainder(heading(v.pose.orientation) - yaw, 2 * math.pi))), abs(v.speed - speed)
            self.worst = [max(a, b) for a, b in zip(self.worst, off)]
            if self.seen % 15 == 0: self.rows.append((t, x, y, p.x, p.y, off[0], speed, v.speed))

    def names(self, m):
        for k in m.markers: self.walkers.add((k.ns, k.text or k.mesh_resource.rsplit('/', 1)[-1]))

    async def until(self, state):
        """Until somebody writes `stop` into the file."""
        clock = asyncio.create_task(self.clock()); t = time.time()
        while state.read_text().strip() != 'stop': await asyncio.sleep(.2)
        clock.cancel(); print('web -> ROS: น้องส้ม rides a tuk-tuk in the web game, /web/vehicles says where\n  second     it is at           ROS has it at    apart   speed  in ROS')
        for r in self.rows: print(f'  {r[0]:6.1f}   {r[1]:6.2f} {r[2]:7.2f}    {r[3]:6.2f} {r[4]:7.2f}   {r[5]:5.2f} m   {r[6]:5.2f}   {r[7]:5.2f}')
        print(f'  greatest error in some {len(self.rows) * 15} messages: {self.worst[0]:.2f} m, {self.worst[1]:.1f} degrees, {self.worst[2]:.2f} m/s')
        print('  markers in /web/players:', ', '.join(sorted(' '.join(w) for w in self.walkers)))
        for p in Path('/proc').glob('[0-9]*'):
            with suppress(OSError, IndexError):
                if 'python' in (line := (p / 'cmdline').read_bytes().decode().split('\0'))[0] and line[1].endswith('yipeng_bridge/bridge_node'):
                    f = (p / 'stat').read_text().rsplit(')', 1)[1].split(); print(f'  the bridge used {(int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK") / (time.time() - t) * 100:.0f} % of one CPU over {time.time() - t:.0f} s')
        (state.parent / 'ros.json').write_text(json.dumps(dict(worst=self.worst, rows=len(self.rows))))


async def main():
    with rclpy.init():
        node = Fake(*sys.argv[1:3])
        async with node: await node.until(Path(sys.argv[3])); sys.stdout.flush(); os._exit(0)

if __name__ == '__main__': asyncio.run(main())
