"""The traffic. Out: /traffic/vehicles (yipeng_msgs/VehicleArray, 20 a second), /tf map -> traffic/<id> -> traffic/<id>/front and /rear (the axles, they roll),
/traffic/bodies (MarkerArray, kept: a mesh fixed to each frame, so only the frames move), /traffic/boxes (the same as plain boxes). In: /tuktuk/vehicle and /web/vehicles, the ones the drivers have to look out for."""
import math, time
import rclpy
from geometry_msgs.msg import TransformStamped, Vector3
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import ColorRGBA
from tf2_msgs.msg import TFMessage
from visualization_msgs.msg import Marker, MarkerArray
from yipeng_city.marks import KEPT, heading, marker, pose, rgba, turn
from yipeng_city.town import Town
from yipeng_msgs.msg import Vehicle, VehicleArray
from .sim import Traffic

HZ = 20


class TrafficNode(Node):
    def __init__(self):
        super().__init__('traffic')
        town = Town(self.declare_parameter('data', '').value or None)
        self.sim = Traffic(town.roads, town.vehicles, self.declare_parameter('vehicles', 90).value, self.declare_parameter('seed', 1).value, town.walls); self.kinds = town.vehicles
        self.out = self.create_publisher(VehicleArray, '/traffic/vehicles', 10); self.tf = self.create_publisher(TFMessage, '/tf', 50)
        bodies = self.create_publisher(MarkerArray, '/traffic/bodies', KEPT); marks = []
        for i, kind in enumerate(self.sim.fleet):
            for k, (frame, mesh) in enumerate((('', self.sim.paint[i]), ('/front', 'front'), ('/rear', 'rear'))):
                m = marker(('body', 'front', 'rear')[k], i, Marker.MESH_RESOURCE, rgba((0, 0, 0), 0), frame=f'traffic/{i}{frame}', locked=True)
                m.mesh_resource = f'package://yipeng_traffic/meshes/{kind}_{mesh}.glb'; m.mesh_use_embedded_materials = True; marks.append(m)
        bodies.publish(MarkerArray(markers=marks)); boxes = self.create_publisher(MarkerArray, '/traffic/boxes', KEPT)   # for whoever cannot load the models, a recording for example
        size = lambda i: self.kinds[self.sim.fleet[i]]; paint = lambda i: [c / 255 for c in size(i)['paints'][self.sim.paint[i]]]
        boxes.publish(MarkerArray(markers=[marker('box', i, Marker.CUBE, rgba(paint(i)), (size(i)['long'], size(i)['wide'], size(i)['high']), pose(0, 0, z=size(i)['high'] / 2), f'traffic/{i}', locked=True) for i in range(len(self.sim.fleet))]))
        self.others, self.roll = {}, [0.] * len(self.sim.fleet)
        for topic in ('/tuktuk/vehicle', '/web/vehicles'): self.create_subscription(VehicleArray, topic, lambda m, t=topic: self.others.__setitem__(t, (time.monotonic(), m)), 5)
        self.last = self.get_clock().now(); self.create_timer(1 / HZ, self.tick); self.create_timer(30, self.tell)

    def tick(self):
        now = self.get_clock().now(); dt = min(.2, max(0., (now - self.last).nanoseconds / 1e9)); self.last = now
        if not dt: return
        self.sim.obstacles = [(v.pose.position.x, v.pose.position.y, heading(v.pose.orientation), v.size.x / 2, v.size.y / 2, v.speed) for t, m in self.others.values() if time.monotonic() - t < 1 for v in m.vehicles]
        self.sim.time = now.nanoseconds / 1e9 - dt   # the lights go by the clock everybody has
        for k in range(n := max(1, round(dt * 20))): self.sim.step(dt / n)
        stamp = now.to_msg(); out, tf = VehicleArray(), TFMessage(); out.header.frame_id = 'map'; out.header.stamp = stamp; here = set()
        for c in self.sim.cars:
            k = self.kinds[c.kind]; p = [v / 255 for v in k['paints'][c.paint]]; here.add(c.id)
            out.vehicles.append(Vehicle(source=Vehicle.SOURCE_TRAFFIC, id=c.id, kind=c.kind, pose=pose(c.x, c.y, c.yaw), speed=c.v, size=Vector3(x=k['long'], y=k['wide'], z=k['high']), paint=ColorRGBA(r=p[0], g=p[1], b=p[2], a=1.)))
        for i in range(len(self.sim.fleet)):   # who is on the way to the next street waits below the ground
            t = TransformStamped(child_frame_id=f'traffic/{i}'); t.header.frame_id = 'map'; t.header.stamp = stamp; t.transform.translation.z = -200.; tf.transforms.append(t)
        for c in self.sim.cars:
            t = tf.transforms[c.id].transform; t.translation.x, t.translation.y, t.translation.z = c.x, c.y, .12; t.rotation = turn(c.yaw)
            k = self.kinds[c.kind]; r = k['wheels'][0]['r']; a = self.roll[c.id] = math.remainder(self.roll[c.id] + c.v * dt / r, 2 * math.pi)
            for part, x in k['axles'].items():
                w = TransformStamped(child_frame_id=f'traffic/{c.id}/{part.lower()}'); w.header.frame_id = f'traffic/{c.id}'; w.header.stamp = stamp
                w.transform.translation.x, w.transform.translation.z = x, r; w.transform.rotation.y, w.transform.rotation.w = math.sin(a / 2), math.cos(a / 2); tf.transforms.append(w)
        self.out.publish(out); self.tf.publish(tf)

    def tell(self):
        s = self.sim; self.get_logger().info(f'{len(s.cars)} on the road, {sum(c.v < .2 for c in s.cars)} stand, {s.gone} went home, {s.lost} of them were stuck, {len(s.touching())} touch')


def main():
    rclpy.init(); node = TrafficNode()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
