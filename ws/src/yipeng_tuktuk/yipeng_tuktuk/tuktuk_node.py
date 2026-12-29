"""ยายสาย's tuk-tuk as a robot.
In:  /cmd_vel (geometry_msgs/Twist, by hand or from any program, comes first) · /guide/cmd_vel (of the guide, counts when nobody else steers)
     /traffic/vehicles, /web/vehicles (what it can run into) · /initialpose (sets it down somewhere else)
Out: /odom (nav_msgs/Odometry, 50 a second) · /tf map -> odom -> base_link · /scan (sensor_msgs/LaserScan, 10 a second, frame laser) · /joint_states
     /tuktuk/body (MarkerArray, kept: ยายสาย, ยายศรี, the kitten and their tuk-tuk) · /tuktuk/vehicle (yipeng_msgs/VehicleArray, 20 a second) · /tuktuk/fix (sensor_msgs/NavSatFix, 2 a second, simulated: the
     true place without the errors of a real receiver) · /tuktuk/clearance (Float32, metres to the nearest thing) · /tuktuk/contacts (UInt32, kept)
A command holds for half a second; after that the tuk-tuk brakes. It cannot turn on the spot: angular.z alone makes it creep ahead with the wheel turned.
knows:=false takes the true place away from it: /odom is what crooked wheels believe (wheels.py), nobody here says map -> odom any more, and /initialpose belongs to
whoever finds out (SLAM, AMCL). /tuktuk/vehicle and /tuktuk/fix stay true: the traffic must see the real tuk-tuk, and a judge needs something to measure against."""
import math
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped, Transform, TransformStamped, Twist, Vector3
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import JointState, LaserScan, NavSatFix, NavSatStatus
from std_msgs.msg import ColorRGBA, Float32, Header, UInt32
from tf2_msgs.msg import TFMessage
from visualization_msgs.msg import Marker, MarkerArray
from yipeng_city.marks import KEPT, heading, marker, pose, rgba, turn
from yipeng_city.town import Town, earth
from yipeng_msgs.msg import Vehicle, VehicleArray
from .wheels import Wheels; from .body import AXLE, HIGH, LONG, SCAN_FAR, SCAN_N, SCAN_WIDE, SCAN_X, SCAN_Z, WIDE, Body; from .lidar import MAST

HOLD, RELEASE = .5, 1.2   # seconds a command holds; seconds after the last touch of a hand until the guide may steer again


class Tuktuk(Node):
    def __init__(self):
        super().__init__('tuktuk')
        p = lambda n, d: self.declare_parameter(n, d).value
        town = Town(p('data', '') or None); at = p('start', [806., -60.5, 3.1416]); self.creep = p('creep', 1.5); self.knows = p('knows', True)
        self.body = Body(town, *map(float, at)); self.odom0 = tuple(map(float, at)); self.spin = 0.
        self.wheel = None if self.knows else Wheels(*map(float, at), size=p('wheel_size', .01), fork=math.radians(p('fork_off', .1)), slip=p('slip', .004), turn=p('slip_turn', .002), seed=p('wheel_seed', 1), book_size=p('book_size', 0.), book_fork=math.radians(p('book_fork', 0.)))
        self.hand = self.guide = (-9e9, 0., 0.); self.cars = {}; self.wheels = {w['n']: w for w in town.vehicles['tuktuk']['wheels']}
        self.odom, self.tf = self.create_publisher(Odometry, '/odom', 10), self.create_publisher(TFMessage, '/tf', 50)
        self.fixed = self.create_publisher(TFMessage, '/tf_static', KEPT)
        self.laser, self.joints = self.create_publisher(LaserScan, '/scan', 5), self.create_publisher(JointState, '/joint_states', 10)
        self.me, self.space = self.create_publisher(VehicleArray, '/tuktuk/vehicle', 10), self.create_publisher(Float32, '/tuktuk/clearance', 10)
        body, marks = self.create_publisher(MarkerArray, '/tuktuk/body', KEPT), []   # the same models as in the URDF, with their own colours, which some viewers drop there
        for i, (frame, mesh) in enumerate([('base_link', m) for m in ('body', 'yaisai', 'yaisri', 'kitten')] + [(f'wheel{k}', f'wheel{k}') for k in (1, 2, 3)]):
            m = marker(mesh, i, Marker.MESH_RESOURCE, rgba((0, 0, 0), 0), frame=frame, locked=True); m.mesh_resource = f'package://yipeng_tuktuk/meshes/{mesh}.glb'; m.mesh_use_embedded_materials = True; marks.append(m)
        marks += [marker('puck', 90, Marker.CYLINDER, rgba((.05, .05, .06)), (.2, .2, .15), frame='lidar', locked=True), marker('puck', 91, Marker.CYLINDER, rgba((.2, .75, .85)), (.205, .205, .05), frame='lidar', locked=True)]
        body.publish(MarkerArray(markers=marks)); box = self.create_publisher(MarkerArray, '/tuktuk/box', KEPT)   # for whoever cannot load the models
        box.publish(MarkerArray(markers=[marker('box', 0, Marker.CUBE, rgba((.18, .44, .71)), (LONG, WIDE, HIGH), pose(0, 0, z=HIGH / 2), 'base_link', locked=True)]))
        self.gps = self.create_publisher(NavSatFix, '/tuktuk/fix', 5)
        self.touched = self.create_publisher(UInt32, '/tuktuk/contacts', KEPT); self.touched.publish(UInt32(data=0)); self.said = 0
        self.create_subscription(Twist, '/cmd_vel', lambda m: setattr(self, 'hand', (self.now(), m.linear.x, m.angular.z)), 10)
        self.create_subscription(Twist, '/guide/cmd_vel', lambda m: setattr(self, 'guide', (self.now(), m.linear.x, m.angular.z)), 10)
        for topic in ('/traffic/vehicles', '/web/vehicles'): self.create_subscription(VehicleArray, topic, lambda m, t=topic: self.see(t, m), 5)
        if self.knows: self.create_subscription(PoseWithCovarianceStamped, '/initialpose', self.put, 5)
        self.anchor(); self.last = self.now(); self.k = 0; self.create_timer(.02, self.tick)
        self.get_logger().info(f'stands at {at[0]:.1f} {at[1]:.1f}')

    def now(self): return self.get_clock().now().nanoseconds / 1e9

    def see(self, topic, m):
        self.cars[topic] = (self.now(), [(v.pose.position.x, v.pose.position.y, heading(v.pose.orientation), v.size.x, v.size.y) for v in m.vehicles])

    def anchor(self):
        t = TransformStamped(child_frame_id='odom'); t.header.frame_id = 'map'; t.header.stamp = self.get_clock().now().to_msg()
        t.transform.translation.x, t.transform.translation.y = self.odom0[:2]; t.transform.rotation = turn(self.odom0[2]); eyes = [TransformStamped(header=Header(frame_id='base_link', stamp=t.header.stamp), child_frame_id=n, transform=Transform(translation=Vector3(x=x, z=z), rotation=turn(0.))) for n, x, z in (('laser', SCAN_X, SCAN_Z), ('lidar', *MAST), ('rear_axle', -AXLE, 0.))]; self.fixed.publish(TFMessage(transforms=[t, *eyes] if self.knows else eyes))

    def put(self, m):
        """Set down somewhere else: odom goes on as if nothing had happened, map -> odom takes the jump."""
        q = m.pose.pose; x, y, yaw = q.position.x, q.position.y, heading(q.orientation)
        if self.body._hits(x, y, yaw): self.get_logger().warning('there is no room for the tuk-tuk'); return
        ox, oy, oa = self.local(); a = yaw - oa
        self.odom0 = (x - ox * math.cos(a) + oy * math.sin(a), y - ox * math.sin(a) - oy * math.cos(a), a)
        self.body.x, self.body.y, self.body.yaw, self.body.v = x, y, yaw, 0.; self.anchor()

    def local(self):
        x0, y0, a = self.odom0; dx, dy = self.body.x - x0, self.body.y - y0
        return dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a), math.remainder(self.body.yaw - a, 2 * math.pi)

    def wish(self, now):
        for t, v, w in (self.hand, self.guide):
            if now - t < HOLD: return (v, w) if v or not w else (self.creep, math.copysign(min(abs(w), .8 * self.creep / 2), w))
            if now - t < RELEASE: return 0., 0.
        return 0., 0.

    def tick(self):
        now = self.now(); dt = min(.1, now - self.last); self.last = now
        if dt <= 0: return
        b = self.body; b.others = [o for t, l in self.cars.values() if now - t < 1 for o in l]
        b.step(dt, *self.wish(now)); self.k += 1; stamp = self.get_clock().now().to_msg()
        x, y, a = self.wheel.step(b.x, b.y, b.yaw) if self.wheel else self.local(); o = Odometry(child_frame_id='base_link'); o.header.frame_id = 'odom'; o.header.stamp = stamp; o.pose.pose = pose(x, y, a)
        o.twist.twist.linear.x, o.twist.twist.linear.y, o.twist.twist.angular.z = b.v, AXLE * b.w, b.w; self.odom.publish(o)
        t = TransformStamped(child_frame_id='base_link'); t.header = o.header; t.transform.translation = Vector3(x=x, y=y, z=.12); t.transform.rotation = turn(a); self.tf.publish(TFMessage(transforms=[t]))
        self.spin += b.v * dt; self.k % 100 or (self.anchor(), self.touched.publish(UInt32(data=b.contacts)))   # again every two seconds, for a viewer that comes late
        if self.k % 2 == 0:
            names = list(self.wheels); j = JointState(name=['steer', *names], position=[b.steer, *(math.remainder(self.spin / self.wheels[n]['r'], 2 * math.pi) for n in names)]); j.header.stamp = stamp; self.joints.publish(j)
        if self.k % 5 == 0:
            r = b.scan(); m = LaserScan(angle_min=-SCAN_WIDE / 2, angle_max=SCAN_WIDE / 2, angle_increment=SCAN_WIDE / (SCAN_N - 1), scan_time=.1, range_min=.05, range_max=SCAN_FAR, ranges=r.astype('f4').tolist())
            m.header.frame_id = 'laser'; m.header.stamp = stamp; self.laser.publish(m); self.space.publish(Float32(data=float(min(99, b.clearance()))))
        if self.k % 25 == 0:
            f = NavSatFix(altitude=310., position_covariance_type=NavSatFix.COVARIANCE_TYPE_UNKNOWN); f.latitude, f.longitude = earth(b.x, b.y); f.status.status = NavSatStatus.STATUS_FIX; f.status.service = NavSatStatus.SERVICE_GPS; f.header.frame_id = 'base_link'; f.header.stamp = stamp; self.gps.publish(f)
        if self.k % 5 in (0, 2):
            v = VehicleArray(vehicles=[Vehicle(source=Vehicle.SOURCE_TUKTUK, id=0, kind='tuktuk', pose=pose(b.x, b.y, b.yaw), speed=b.v, size=Vector3(x=LONG, y=WIDE, z=HIGH), paint=ColorRGBA(r=.18, g=.44, b=.71, a=1.), name='ยายสาย')])
            v.header.frame_id = 'map'; v.header.stamp = stamp; self.me.publish(v)
        if b.contacts != self.said: self.said = b.contacts; self.touched.publish(UInt32(data=b.contacts)); self.get_logger().warning(f'touched a {b.what} at {b.x:.1f} {b.y:.1f}, {b.contacts} so far')


def main():
    rclpy.init(); node = Tuktuk()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
