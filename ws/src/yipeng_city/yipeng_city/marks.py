"""Short ways to write markers."""
import math, numpy as np
from geometry_msgs.msg import Point, Pose, Quaternion, Vector3
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker

# For what is sent once and has to reach whoever comes later (map, houses): "latched".
KEPT = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)

def rgba(c, a=1.): return ColorRGBA(r=float(c[0]), g=float(c[1]), b=float(c[2]), a=float(a))
def hexa(h, a=1.): return rgba([(h >> k & 255) / 255 for k in (16, 8, 0)], a)
def turn(yaw): return Quaternion(z=math.sin(yaw / 2), w=math.cos(yaw / 2))
def heading(q): return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
def pose(x, y, yaw=0., z=0.): return Pose(position=Point(x=float(x), y=float(y), z=float(z)), orientation=turn(yaw))

def marker(ns, id, kind, color, scale=(1, 1, 1), at=None, frame='map', points=None, text='', locked=False):
    m = Marker(ns=ns, id=id, type=kind, action=Marker.ADD, color=color, scale=Vector3(x=float(scale[0]), y=float(scale[1]), z=float(scale[2])), text=text, frame_locked=locked)
    m.header.frame_id = frame; m.pose = at or pose(0, 0)
    if points is not None: m.points = [Point(x=x, y=y, z=z) for x, y, z in np.asarray(points, float).reshape(-1, 3).tolist()]
    return m
