"""The bridge to the web game: who drives here is a player there, and who plays there drives here.

In:  /tuktuk/vehicle, /traffic/vehicles (yipeng_msgs/VehicleArray, frame map)
Out: /web/vehicles (VehicleArray, 15 a second): every other player who rides something on the ground, for the traffic to look out for
     /web/players (visualization_msgs/MarkerArray, 15 a second, each lives a second): who is on foot (ns walkers), what they ride (rides), all names (names)
Parameters: url (ws://host.docker.internal:8862), room (''), share (20: so many vehicles of the traffic, the nearest to Tha Phae Gate, go to the web too), rate (15.)

The server wants a connection for each player, so every vehicle has one and sits on the roof as all players do. One more, the ear, hears the names, the dots
on the map and the clock of the server. While it hears nothing nobody else dials: a web side that is not there costs one quiet try every few seconds."""
import asyncio, math, signal, time
from contextlib import suppress
from functools import partial
from types import SimpleNamespace as Some
import rclpy
from geometry_msgs.msg import Vector3
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.duration import Duration
from rclpy.experimental import AsyncNode
from rclpy.signals import SignalHandlerOptions
from visualization_msgs.msg import Marker, MarkerArray
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException
from yipeng_city.marks import heading, hexa, marker, pose, rgba
from yipeng_city.town import Town
from yipeng_msgs.msg import Vehicle, VehicleArray
from . import wire
from .trail import Trail

TAG = ' · ROS'   # all our players end so, and nobody who does comes back to us, not even one that an earlier bridge has left behind
NAMES = dict(tuktuk='ตุ๊กตุ๊ก', scooter='มอเตอร์ไซค์', songthaew='รถแดง', car='รถเก๋ง', bus='รถเมล์', truck='รถบรรทุก')
COATS = (0xe8d5b1, 0xc97937, 0xeee9df, 0x85898c, 0x25282c, 0x704634, 0x8097a4, 0x9b5b43)   # crowd.js of the game
STEP = 1 / 15       # seconds between two snapshots of the server, and between two places it takes from a player
AGE = STEP / 2      # a place waits between 0 and STEP until the server passes it on: we send where a vehicle will be then, and take what comes as so old
FAR = 380.          # metres; beyond 400 the server tells only a dot
GONE = 2.           # seconds without a message, and what drives there is no longer there
LIVES = Duration(seconds=1).to_msg()   # a marker, unless it is sent again
TROUBLE = (OSError, WebSocketException, asyncio.TimeoutError)


class Bridge(AsyncNode):
    def __init__(self):
        super().__init__('bridge')
        ask = lambda name, value: type(value)(self.declare_parameter(name, value, ParameterDescriptor(dynamic_typing=True)).value)
        self.url, self.room, self.share, self.rate = ask('url', 'ws://host.docker.internal:8862'), ask('room', ''), ask('share', 20), min(15., ask('rate', 15.))
        town = Town(ask('data', '') or None); self.kinds, self.gate, self.box = town.vehicles, town.places['thaphae']['at'], town.roads['box']
        self.ours, self.riders, self.guests = {}, {}, {}   # what drives here, the tasks that carry it over, the players of the web
        self.up, self.skew, self.pongs, self.full, self.ear_at, self.heard = False, None, [], 0., None, None
        for who in ('tuktuk', 'traffic'): self.create_subscription(VehicleArray, dict(tuktuk='/tuktuk/vehicle', traffic='/traffic/vehicles')[who], partial(self.seen, who), 5)
        self.vehicles, self.marks = self.create_publisher(VehicleArray, '/web/vehicles', 10), self.create_publisher(MarkerArray, '/web/players', 10)
        self.create_timer(1 / self.rate, self.tell); self.create_timer(.5, self.pick)

    # ---------- ROS -> web
    def now(self): return self.get_clock().now().nanoseconds / 1e9

    def seen(self, who, m):
        """Keeps where ours are. How fast one turns follows from the message before."""
        now, t = self.now(), m.header.stamp.sec + m.header.stamp.nanosec / 1e9; old, new = self.ours.get(who, (0, {}))[1], {}
        if abs(now - t) > .5: t = now
        for v in m.vehicles:
            if v.kind not in self.kinds: continue
            p, yaw, q, w = v.pose.position, heading(v.pose.orientation), old.get(v.id), 0.
            if q and 0 < t - q.t < .5: w = math.remainder(yaw - q.yaw, wire.TAU) / (t - q.t)
            new[v.id] = Some(t=t, kind=v.kind, x=p.x, y=p.y, z=p.z, yaw=yaw, turn=w if abs(w) < 3 else 0., speed=v.speed)
        self.ours[who] = now, new

    def pick(self):
        """Who has a player in the web. A vehicle of the traffic keeps it for a while when others come nearer: nobody blinks in and out."""
        want, now = set(), self.now()
        for who, (t, list_) in self.ours.items() if self.up else ():
            if now - t > GONE: continue
            if who == 'traffic':
                near = sorted(list_, key=lambda i: math.dist((list_[i].x, list_[i].y), self.gate))
                stay = [i for i in near[:self.share * 3 // 2] if (who, i) in self.riders][:self.share]; list_ = stay + [i for i in near if i not in stay][:self.share - len(stay)]
            want |= {(who, i) for i in list_}
        for key in list(self.riders):
            if key not in want or self.riders[key].done(): self.riders.pop(key).cancel()
        if time.monotonic() > self.full: self.riders |= {key: asyncio.create_task(self.ride(*key)) for key in want - self.riders.keys()}

    def dial(self): return connect(self.url, origin=self.url.replace('ws', 'http', 1).rstrip('/'), compression=None, proxy=None, open_timeout=4, close_timeout=1, ping_interval=5, ping_timeout=5)

    async def ride(self, who, id):
        """The player who sits on this vehicle, as long as it drives here."""
        with suppress(*TROUBLE):
            async with self.dial() as ws:
                if not (me := self.ours[who][1].get(id)): return
                name = 'ยายสาย' if who == 'tuktuk' else f'{NAMES[me.kind]} {id}'
                await ws.send(wire.hello(name + TAG, id % 8, self.room)); reader = asyncio.create_task(self.listen(ws))
                seq, last, at, due = 0, None, 0., time.monotonic()
                try:
                    while (t := self.now()) - self.ours[who][0] < GONE and (v := self.ours[who][1].get(id)):
                        dt = min(.3, max(0., t + AGE - v.t)); yaw = v.yaw + v.turn * dt; h = v.yaw + v.turn * dt / 2
                        p = wire.seat(v.kind, v.x + v.speed * dt * math.cos(h), v.y + v.speed * dt * math.sin(h), yaw, v.speed, wire.YAI_SAI if who == 'tuktuk' else wire.CAT, v.z)
                        if p != last or t - at > 1: seq += 1; await ws.send(wire.move(seq, int(time.monotonic() * 1000) & 0xffffffff, p)); last, at = p, t
                        due = max(due + 1 / self.rate, time.monotonic() - .1)
                        # Whoever sends just as the server looks is seen now twice in the same place and now two steps ahead: slowly we move to the middle between two looks.
                        if self.heard: due += .05 * math.remainder(self.heard + STEP / 2 - due, STEP)
                        await asyncio.sleep(max(0, due - time.monotonic()))
                finally: reader.cancel()

    async def listen(self, ws):
        with suppress(*TROUBLE):
            async for b in ws: self.hear(*wire.server(b, self.guests.__contains__))

    # ---------- web -> ROS
    async def ear(self):
        """Always on the line. Told is only what changes, not every try."""
        wait, told = 1., None
        def tell(up, text):
            nonlocal told
            if told != up: told = up; self.get_logger().info(text)
        while True:
            with suppress(*TROUBLE):
                async with self.dial() as ws:
                    await ws.send(wire.hello('หู' + TAG, 0, self.room)); beat = None
                    try:
                        async for b in ws:
                            kind, m = wire.server(b, self.guests.__contains__)
                            if kind == 'welcome':
                                self.guests.clear(); self.pongs.clear(); self.skew, self.ear_at, self.up, wait = None, None, True, 1.; beat = asyncio.create_task(self.beat(ws))
                                for p in m['players']: self.come(p)
                                tell(True, f'On the line with the web game at {self.url}, {len(self.guests)} others are there')
                            elif kind == 'refused': tell(False, 'The web game is full, I try again'); break
                            elif kind == 'joined': self.come(m['player'])
                            elif kind == 'left': self.guests.pop(m['id'], None)
                            elif kind == 'pong':
                                rtt = time.monotonic() * 1000 - m['ms']; self.pongs = self.pongs[-9:] + [(rtt, m['serverMs'] - m['ms'] - rtt / 2)]; self.skew = min(self.pongs)[1]
                            elif kind == 'spots':
                                for p in m['players']:
                                    if g := self.guests.get(p['id']): g.dot = time.monotonic(), p['x'], -p['z']
                            else: self.hear(kind, m)
                    finally:
                        self.up = False
                        if beat: beat.cancel()
            tell(False, f'Nobody answers at {self.url}, I wait and try again'); self.pick()
            await asyncio.sleep(wait); wait = min(5., wait * 1.5)

    async def beat(self, ws):
        """Asks the server for its clock, first often and then every second, and goes where it has to listen."""
        n = seq = 0
        with suppress(*TROUBLE):
            while True:
                await ws.send(wire.ping(int(time.monotonic() * 1000))); n += 1
                if n > 5 and (at := self.lonely()): seq += 1; self.ear_at = at; await ws.send(wire.move(seq, 0, wire.seat('scooter', *at, 0., z=-1000.)))
                await asyncio.sleep(.2 if n < 6 else 1.)

    def lonely(self):
        """Somebody in the town with none of our vehicles in reach is only a dot. Then the ear gets a place too, 250 m beside and deep below the ground, where it is in nobody's way."""
        t = time.monotonic(); near = lambda g, at: math.dist(g.dot[1:], at) < FAR; ours = [(v.x, v.y) for who, i in self.riders if (v := self.ours[who][1].get(i))]
        far = [g for g in self.guests.values() if t - g.dot[0] < 3 and self.box[0] < g.dot[1] < self.box[2] and self.box[1] < g.dot[2] < self.box[3] and not any(near(g, at) for at in ours)]
        return (far[0].dot[1] + 250, far[0].dot[2]) if far and not (self.ear_at and any(near(g, self.ear_at) for g in far)) else None

    def come(self, p):
        if not p['name'].endswith(TAG): self.guests[p['id']] = Some(name=p['name'], coat=p['coat'] % 8, trail=Trail(), kind=None, who=0, t=-9., dot=(-9., 0., 0.))

    def hear(self, kind, m):
        if kind == 'refused': self.full = time.monotonic() + 10   # 64 players in a room: those who came first stay, the others ask again later
        if kind != 'snapshot': return
        self.heard = time.monotonic()
        for p in m['players'] if self.skew is not None else ():
            g = self.guests[p['id']]; kind, x, y, z, yaw = wire.under(p['pose'])
            if kind != g.kind: g.trail, g.kind = Trail(), kind
            g.trail.add(m['ms'] / 1000 - AGE, x, y, z, yaw); g.who, g.t = p['pose']['who'], time.monotonic(); g.dot = g.t, x, y

    def tell(self):
        if not self.up: return
        stamp = self.get_clock().now().to_msg(); t = time.monotonic(); out, marks = VehicleArray(), []; out.header.frame_id = 'map'; out.header.stamp = stamp
        def mark(ns, id, kind, colour, *a, **k):
            m = marker(ns, id, kind, colour, *a, **k); m.header.stamp = stamp; m.lifetime = LIVES; marks.append(m); return m
        for id, g in self.guests.items():
            if t - g.dot[0] > 3: continue   # has not said where it is, or not for a while
            x, y, high = *g.dot[1:], 0.
            if t - g.t < 2 and self.skew is not None:
                x, y, z, yaw, speed = g.trail.at(t + self.skew / 1000); size = self.kinds.get(g.kind)
                if size:
                    n = g.coat % len(size['paints']); paint = rgba([v / 255 for v in size['paints'][n]]); high = z + size['high'] + .8
                    m = mark('rides', id, Marker.MESH_RESOURCE, rgba((0, 0, 0), 0), at=pose(x, y, yaw, z + .12)); m.mesh_resource = f'package://yipeng_traffic/meshes/{g.kind}_{n}.glb'; m.mesh_use_embedded_materials = True
                    if abs(z) < 2.5:   # a tuk-tuk of the web game can fly, and is in nobody's way then
                        out.vehicles.append(Vehicle(source=Vehicle.SOURCE_WEB, id=id, kind=g.kind, pose=pose(x, y, yaw, z), speed=speed, size=Vector3(x=size['long'], y=size['wide'], z=size['high']), paint=paint, name=g.name))
                elif g.kind: high = z + 3.5   # a boat or a plane: only the name
                else: tall = 1.6 if g.who else .5; high = z + tall; mark('walkers', id, Marker.CYLINDER, hexa(COATS[g.coat]), (.5, .5, tall), pose(x, y, yaw, z + tall / 2))
            mark('names', id, Marker.TEXT_VIEW_FACING, hexa(0xffd58a), (0, 0, 2.2), pose(x, y, z=high + 1.6), text=g.name)
        self.vehicles.publish(out); self.marks.publish(MarkerArray(markers=marks))


async def live():
    with rclpy.init(signal_handler_options=SignalHandlerOptions.NO):
        node = Bridge()
        async with node:
            for s in (signal.SIGINT, signal.SIGTERM): asyncio.get_running_loop().add_signal_handler(s, asyncio.current_task().cancel)
            try: await node.ear()
            finally:
                left = list(node.riders.values())
                for r in left: r.cancel()
                await asyncio.gather(*left, return_exceptions=True)


def main():
    with suppress(asyncio.CancelledError): asyncio.run(live())
