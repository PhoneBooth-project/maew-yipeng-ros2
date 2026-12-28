"""The guide: drives the tuk-tuk to a place by itself.
In:  /go_to_place (action yipeng_msgs/GoToPlace, a place out of places.json or a pose) · /goal_pose (geometry_msgs/PoseStamped, a click in the viewer) · /guide/go (std_msgs/String,
     the id of a place, or `stop`, or `tour`: the buttons of the viewer)
     /tuktuk/vehicle (where it is: given, not measured) · /traffic/vehicles, /web/vehicles · /traffic_lights · /scan · /tuktuk/clearance, /tuktuk/contacts
Out: /guide/cmd_vel (geometry_msgs/Twist, 10 a second) · /guide/path (nav_msgs/Path, kept) · /guide/state (std_msgs/String, for people) · /guide/mode (String, one word)
     /guide/route (foxglove_msgs/GeoJSON, kept: the same way for a real map)
tour: a list of places; when nobody asks for anything it drives from one to the next, and round again."""
import json, math, time
import numpy as np
import rclpy
from foxglove_msgs.msg import GeoJSON
from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import Path
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.task import Future
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float32, String, UInt32
from yipeng_city.marks import KEPT, heading, pose
from yipeng_city.town import Town, earth
from yipeng_msgs.action import GoToPlace
from yipeng_msgs.msg import TrafficLightArray, VehicleArray
from yipeng_tuktuk.body import SCAN_X
from .drive import Driver, again, unknown
from .plan import NoWay, Planner

SAY = dict(driving='driving', light='waiting for the light', behind='behind a vehicle', blocked='something stands in the way', arrived='arrived', lost='looking for the way again')


class Guide(Node):
    def __init__(self):
        super().__init__('guide'); p = lambda n, d: self.declare_parameter(n, d).value
        self.town = Town(p('data', '') or None); self.tour = [t for t in p('tour', '').split(',') if t]; self.pause = p('tour_pause', 8.); self.planner = Planner(self.town); self.stop_no = -1
        self.me = self.driver = self.goal = self.ride = self.seen = None; self.cars, self.lamps, self.room, self.contacts = {}, {}, 99., 0; self.rest_until = time.monotonic() + 6; self.detours = 0
        self.cmd, self.line, self.say = self.create_publisher(Twist, '/guide/cmd_vel', 10), self.create_publisher(Path, '/guide/path', KEPT), self.create_publisher(String, '/guide/state', KEPT); self.said = self.was = None
        self.mode, self.route = self.create_publisher(String, '/guide/mode', KEPT), self.create_publisher(GeoJSON, '/guide/route', KEPT); self.create_subscription(String, '/guide/go', self.asked, 5)
        self.create_subscription(VehicleArray, '/tuktuk/vehicle', self.here, 5); self.create_subscription(LaserScan, '/scan', self.look, 5); self.create_subscription(PoseStamped, '/goal_pose', self.clicked, 5)
        self.create_subscription(TrafficLightArray, '/traffic_lights', lambda m: self.lamps.update({(l.crossing, l.axis): (l.state, l.remaining, time.monotonic()) for l in m.lights}), 5)
        self.create_subscription(Float32, '/tuktuk/clearance', lambda m: setattr(self, 'room', m.data), 5); self.create_subscription(UInt32, '/tuktuk/contacts', lambda m: setattr(self, 'contacts', m.data), KEPT)
        for t in ('/traffic/vehicles', '/web/vehicles'): self.create_subscription(VehicleArray, t, lambda m, t=t: self.cars.__setitem__(t, (time.monotonic(), [(v.pose.position.x, v.pose.position.y, heading(v.pose.orientation), v.size.x, v.size.y, v.speed) for v in m.vehicles])), 5)
        self.action = ActionServer(self, GoToPlace, '/go_to_place', self.execute, goal_callback=self.may, cancel_callback=lambda g: CancelResponse.ACCEPT)
        self.last = time.monotonic(); self.create_timer(.1, self.tick); self.tell('ready'); self.get_logger().info(f'knows {len(self.town.places)} places' + (f', tour: {", ".join(self.tour)}' if self.tour else ''))

    # ---------- what comes in
    def here(self, m):
        if m.vehicles: v = m.vehicles[0]; self.me = (v.pose.position.x, v.pose.position.y, heading(v.pose.orientation)); self.v = v.speed
    def look(self, m):
        if not self.me: return
        r = np.asarray(m.ranges, float); ok = np.isfinite(r) & (r < m.range_max); a = m.angle_min + m.angle_increment * np.flatnonzero(ok) + self.me[2]; x, y = self.me[0] + SCAN_X * math.cos(self.me[2]), self.me[1] + SCAN_X * math.sin(self.me[2])
        self.seen = np.stack([x + r[ok] * np.cos(a), y + r[ok] * np.sin(a)], 1)
    def clicked(self, m):
        self.finish(False, 'somebody clicked on another place'); self.begin((m.pose.position.x, m.pose.position.y), heading(m.pose.orientation), f'{m.pose.position.x:.0f} {m.pose.position.y:.0f}')
    def asked(self, m):
        """A button of the viewer: a place, `stop`, or `tour` for a round of places."""
        t = m.data.strip()
        if t not in ('stop', 'tour') and t not in self.town.places: self.get_logger().warning(f'no such place: {t[:40]!r}'); return
        self.finish(False, 'somebody pressed a button'); self.tour = []
        if t == 'tour': self.tour, self.rest_until = ['thaphae', 'somphet', 'threekings', 'chiangmaigate'], 0.
        elif t != 'stop' and self.me: p = self.town.places[t]; self.begin(p['kerb'][:2], p['kerb'][2], p['en'])
    def may(self, goal):
        ok = self.me is not None and (not goal.place or goal.place in self.town.places); return GoalResponse.ACCEPT if ok else GoalResponse.REJECT
    def others(self): now = time.monotonic(); return [o for t, l in self.cars.values() if now - t < 1 for o in l]
    def lights(self, crossing, axis, both):
        """What the topic says; if it is silent, nobody drives on: red."""
        s = self.lamps.get((crossing, axis)); return s[:2] if s and time.monotonic() - s[2] < 1.5 else (0, 9.)

    # ---------- a ride
    async def execute(self, handle):
        g = handle.request; self.finish(False, 'another ride came first'); done = Future()
        if g.place: p = self.town.places[g.place]; k = p.get('kerb') or (*p['at'], None); at, yaw, name = k[:2], k[2], p['en']
        else: q = g.pose.pose; at, yaw, name = (q.position.x, q.position.y), heading(q.orientation), 'the pose'
        self.ride = (handle, done); self.begin(at, yaw, name); ok, message, way, seconds, contacts, least = await done
        r = GoToPlace.Result(arrived=ok, message=message, distance=float(way), seconds=float(seconds), contacts=int(contacts), least_clearance=float(least))
        if handle.is_cancel_requested: handle.canceled()
        elif ok: handle.succeed()
        else: handle.abort()
        return r

    def begin(self, at, yaw, name):
        self.goal = (at, yaw, name); self.began, self.way, self.least, self.before, self.at, self.detours = time.monotonic(), 0., 99., self.contacts, self.me, 0
        self.tell(f'looking for the way to {name}'); self.cmd.publish(Twist())
        if math.hypot(at[0] - self.me[0], at[1] - self.me[1]) < .9: self.finish(True, f'already at {name}')   # an empty way once stopped the whole node
        else: self.go()

    def go(self, extra=None):
        try: self.driver = Driver(self.planner.plan(self.me, self.goal[0], self.goal[1]), self.planner.heading) if extra is None else again(self.planner, self.driver, self.me, self.goal[0], self.goal[1], extra)
        except NoWay as e:
            if extra is None: self.finish(False, str(e))
            return False
        w = self.driver.way; m = Path(); m.header.frame_id = 'map'; m.header.stamp = self.get_clock().now().to_msg()
        for i in range(0, len(w.p), 2): q = PoseStamped(pose=pose(self.driver.cx[i], self.driver.cy[i], w.yaw[i], .25)); q.header = m.header; m.poses.append(q)
        spots = [[round(q, 7) for q in earth(x, y)[::-1]] for x, y in zip(self.driver.cx[::4], self.driver.cy[::4])]
        self.route.publish(GeoJSON(geojson=json.dumps(dict(type='FeatureCollection', features=[dict(type='Feature', geometry=dict(type='LineString', coordinates=spots), properties=dict(name=f'to {self.goal[2]}', style=dict(color='#ff9d3b', weight=5, opacity=.9)))]))))
        self.line.publish(m); self.get_logger().info(f'to {self.goal[2]}: {w.length:.0f} m, {len(w.stops)} traffic lights, the tightest place leaves {w.room.min():.2f} m'); self.last = time.monotonic(); return True

    def finish(self, ok, message):
        ride, self.ride, was, self.driver = self.ride, None, self.driver or self.goal, None; self.goal = None; self.cmd.publish(Twist())
        if was: self.rest_until = time.monotonic() + self.pause; self.tell(message); self.get_logger().info(f'{message} after {self.way:.0f} m and {time.monotonic() - self.began:.0f} s, {self.contacts - self.before} contacts, least room {self.least:.2f} m')
        if ride: ride[1].set_result((ok, message, self.way, time.monotonic() - self.began, self.contacts - self.before, self.least))

    def tick(self):
        now = time.monotonic(); dt = min(.3, now - self.last); self.last = now
        if not self.me: return
        if not self.driver:
            if self.tour and not self.goal and now > self.rest_until: self.stop_no = (self.stop_no + 1) % len(self.tour); p = self.town.places[self.tour[self.stop_no]]; self.begin(p['kerb'][:2], p['kerb'][2], p['en'])
            return
        if self.ride and self.ride[0].is_cancel_requested: self.finish(False, 'cancelled'); return
        self.way += math.hypot(self.me[0] - self.at[0], self.me[1] - self.at[1]); self.at = self.me; self.least = min(self.least, self.room)
        others = self.others(); v, w = self.driver.step(dt, self.me, self.v, others, self.lights, self.seen); s = self.driver.state
        t = Twist(); t.linear.x, t.angular.z = float(v), float(w); self.cmd.publish(t); self.tell(f'{SAY.get(s, s)}, {self.driver.left:.0f} m to {self.goal[2]}')
        if self.ride: self.ride[0].publish_feedback(GoToPlace.Feedback(state=SAY.get(s, s), remaining=float(self.driver.left)))
        if s == 'arrived' and abs(self.v) < .05: self.finish(True, f'arrived at {self.goal[2]}')
        elif s == 'lost' or self.driver.stuck > self.driver.patience:
            self.detours += 1; self.driver.stuck = 0
            if self.detours > 12: self.finish(False, f'no way on: {SAY.get(s, s)}'); return
            self.cmd.publish(Twist()); self.go(unknown(self.driver, others, self.seen))

    def tell(self, text):
        word = (self.driver.state if self.driver else 'waiting') if text != 'ready' else 'waiting'
        if word != self.was: self.was = word; self.mode.publish(String(data=word))
        if text != self.said: self.said = text; self.say.publish(String(data=text))


def main():
    rclpy.init(); node = Guide()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
