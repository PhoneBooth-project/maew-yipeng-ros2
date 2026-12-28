"""The proof, a node that only listens and asks: first it drives by hand, then it sends the tuk-tuk from the square through Tha Phae Gate and on through the
traffic, and measures with its own eyes: does it go through the gate, does it arrive, does it touch anything. Prints the numbers, writes them as JSON, ends with 0 or 1."""
import json, math, sys, time
import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import JointState, LaserScan
from tf2_msgs.msg import TFMessage
from yipeng_city.marks import KEPT, heading
from yipeng_city.town import Near, Town, into, room
from yipeng_msgs.action import GoToPlace
from yipeng_msgs.msg import StationReading, TrafficLightArray, VehicleArray
from yipeng_tuktuk.body import LONG, WIDE, touch

GATE_X, GATE_Y = 775.6, (-61.6, -57.4)   # between the wings of the door
RATES = {'/odom': (Odometry, 45), '/scan': (LaserScan, 8), '/joint_states': (JointState, 20), '/traffic/vehicles': (VehicleArray, 17), '/tuktuk/vehicle': (VehicleArray, 17), '/traffic_lights': (TrafficLightArray, 4)}


class Prove(Node):
    def __init__(self):
        super().__init__('prove'); p = lambda n, d: self.declare_parameter(n, d).value; self.out, self.rides = p('out', '/out/prove.json'), p('rides', 'thaphae,somphet').split(',')
        self.town = Town(); self.walls, self.count, self.me, self.cars, self.gate, self.least, self.hits, self.near, self.odom, self.frames, self.map = Near(self.town.walls), {}, None, [], [], 99., 0, set(), None, set(), None
        for t, (kind, _) in RATES.items(): self.create_subscription(kind, t, lambda m, t=t: self.got(t, m), 20)
        self.create_subscription(TFMessage, '/tf', lambda m: self.frames.update(t.child_frame_id for t in m.transforms), 50); self.create_subscription(TFMessage, '/tf_static', lambda m: self.frames.update(t.child_frame_id for t in m.transforms), QoSProfile(depth=20, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL))   # two nodes speak there
        self.create_subscription(OccupancyGrid, '/map', lambda m: setattr(self, 'map', (m.info.width, m.info.height, m.info.resolution)), KEPT)
        self.stations = set(); [self.create_subscription(StationReading, f'/stations/{i}/reading', lambda m: self.stations.add((m.station, m.simulated)), 5) for i in ('dust_oldtown', 'flood_mengrai')]
        self.hand = self.create_publisher(Twist, '/cmd_vel', 5); self.client = ActionClient(self, GoToPlace, '/go_to_place'); self.lines, self.bad = [], []

    def got(self, topic, m):
        self.count[topic] = self.count.get(topic, 0) + 1
        if topic == '/odom': self.odom = m
        if topic == '/traffic/vehicles': self.cars = [(v.id, v.pose.position.x, v.pose.position.y, heading(v.pose.orientation), v.size.x, v.size.y) for v in m.vehicles]
        if topic == '/tuktuk/vehicle':
            v = m.vehicles[0]; x, y, a = v.pose.position.x, v.pose.position.y, heading(v.pose.orientation)
            if self.me and self.me[0] > GATE_X >= x: self.gate.append(self.me[1] + (y - self.me[1]) * (self.me[0] - GATE_X) / (self.me[0] - x))
            self.me = (x, y, a); near = {i for i, *o in self.cars if math.hypot(o[0] - x, o[1] - y) < 9 and touch((x, y, a, LONG, WIDE), o)}; self.hits += len(near - self.near); self.near = near
            self.least = min(self.least, room(into(self.walls(x, y), x, y, a), LONG, WIDE))

    def wait(self, until, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not until(): rclpy.spin_once(self, timeout_sec=.05)
        return until()

    def check(self, good, text): self.lines.append((bool(good), text)); print(('  ok   ' if good else '  BAD  ') + text, flush=True); self.bad += [] if good else [text]

    def run(self):
        t0 = time.monotonic(); up = self.wait(lambda: self.me and self.cars and self.map and len(self.count) == len(RATES) and len(self.stations) == 2, 40) and self.client.wait_for_server(timeout_sec=10.)
        self.check(up, f'everything is there after {time.monotonic() - t0:.1f} s: map {self.map}, {len(self.cars)} vehicles, {len(self.stations)} of 2 stations asked, topics {len(self.count)} of {len(RATES)}')
        if not up: return self.end()
        # by hand: two seconds backwards
        x0 = self.odom.pose.pose.position.x; t = Twist(); t.linear.x = -1.; end = time.monotonic() + 2
        while time.monotonic() < end: self.hand.publish(t); rclpy.spin_once(self, timeout_sec=.05)
        self.wait(lambda: abs(self.odom.twist.twist.linear.x) < .01, 3); d = self.odom.pose.pose.position.x - x0; self.check(-2.8 < d < -1.2, f'by hand with /cmd_vel: two seconds at -1 m/s moved it {d:.2f} m, and without commands it stands')
        self.count.clear(); r0 = time.monotonic()
        for ride in self.rides:
            goal = GoToPlace.Goal(place=ride); f = self.client.send_goal_async(goal); self.wait(f.done, 10); h = f.result() if f.done() else None
            if not h or not h.accepted: self.check(False, f'{ride}: the guide does not take the ride'); continue
            f = h.get_result_async(); self.wait(f.done, 420)
            if not f.done(): self.check(False, f'{ride}: not there after 420 s'); h.cancel_goal_async(); self.wait(lambda: False, 1); continue
            r = f.result().result; k = self.town.places[ride]['kerb']; off = math.hypot(self.me[0] - k[0], self.me[1] - k[1])
            self.check(r.arrived and off < 1.2, f'{ride}: {r.message}, {off:.2f} m from the kerb, {r.distance:.0f} m in {r.seconds:.0f} s')
            self.check(r.contacts == 0, f'{ride}: the tuk-tuk counted {r.contacts} contacts, least room to anything {r.least_clearance:.2f} m')
        took = time.monotonic() - r0
        if 'thaphae' in self.rides: self.check(self.gate and GATE_Y[0] + WIDE / 2 < self.gate[0] < GATE_Y[1] - WIDE / 2, f'through Tha Phae Gate at y {self.gate[0]:.2f}, the wings stand at {GATE_Y[0]} and {GATE_Y[1]}' if self.gate else 'never went through the gate')
        self.check(self.least > .03, f'seen from outside: least room to walls {self.least:.2f} m'); self.check(self.hits == 0, f'seen from outside: touched {self.hits} vehicles')
        rates = {t: self.count.get(t, 0) / took for t in RATES}; self.check(all(rates[t] >= m for t, (_, m) in RATES.items()), 'a second: ' + ', '.join(f'{t} {r:.0f}' for t, r in rates.items()))
        need = {'odom', 'base_link', 'laser', 'wheel1', 'wheel2', 'wheel3', 'traffic/0', 'traffic/0/front'}; self.check(need <= self.frames, f'{len(self.frames)} frames in /tf, missing: {sorted(need - self.frames) or "none"}')
        self.check(all(s for _, s in self.stations), 'the stations say that they are simulated'); return self.end()

    def end(self):
        print(('PASSED' if not self.bad else 'FAILED') + f' {len(self.lines) - len(self.bad)} of {len(self.lines)}', flush=True)
        with open(self.out, 'w') as f: json.dump(dict(passed=not self.bad, checks=self.lines), f, indent=1, ensure_ascii=False)
        return int(bool(self.bad))


def main():
    rclpy.init(); node = Prove()
    try: code = node.run()
    except KeyboardInterrupt: code = 1
    node.destroy_node(); rclpy.try_shutdown(); sys.exit(code)
