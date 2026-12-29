# ภาคผนวก ข: โค้ดเต็มของไฟล์หลัก

พิมพ์ตามไฟล์จริงทุกบรรทัดจาก repo `PhoneBooth-project/maew-yipeng-ros2` ที่ commit `71f0ee0` (29 ธันวาคม 2026) โค้ดเป็นใบอนุญาต MIT เอาไปใช้ได้ บรรทัดในไฟล์จริงยาวกว่านี้ ไฟล์อื่นอยู่ใน repo เดียวกัน

บรรทัดที่ยาวเกิน 100 ตัวอักษรพับลงมาบรรทัดใหม่ ขึ้นต้นด้วย `|` ถ้าพิมพ์ตามให้ต่อกลับเป็นบรรทัดเดียว

## `docker/Dockerfile.nav`

กล่องที่มี SLAM กับ Nav2 (บทที่ 1) · 4 บรรทัด

```
# Volume 2: the same town, plus SLAM and Nav2. Built on the image of volume 1.
FROM yipeng-ros2
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-lyrical-slam-toolbox ros-lyrical-navigation2 ros-lyrical-nav2-bringup ros-lyrical-robot-loca
    | lization
```

## `nav/live.sh`

เปิดเมืองพร้อมจอดู (บทที่ 1, 2) · 7 บรรทัด

```bash
#!/bin/bash
# nav/live.sh slam|nav [launch arguments ...]   the same as slam.sh and ride.sh, but to look at: wit
    | h a viewer of its own beside the town of start.sh; prints the link.   nav/live.sh stop
cd "$(dirname "$0")/.." || exit 1; what=$1; shift; export YIPENG_PORT=${YIPENG_PORT:-8798} YIPENG_VI
    | EW=${YIPENG_VIEW:-8098} YIPENG_DATA=${YIPENG_DATA:-8775}; mkdir -p out/nav/live
docker stop -t 5 yipeng2-live yipeng2-view >/dev/null 2>&1; [ "$what" = stop ] && exit; sleep 1
docker run -d --rm --name yipeng2-view --label yipeng=2 -p 127.0.0.1:$YIPENG_VIEW:8080 -v "$PWD/view
    | :/src/layouts:ro" ghcr.io/lichtblick-suite/lichtblick:1.32.1 >/dev/null || exit 1
IMAGE=yipeng-ros2-nav NAME=yipeng2-live PORTS="-p 127.0.0.1:$YIPENG_DATA:8765" nohup docker/ros.sh r
    | os2 launch yipeng_nav "$what.launch.py" out:=/out/nav/live/$what "$@" > out/nav/live/log.txt 2
    | >&1 &
view/share.sh "${LAYOUT:-$what}" || echo "no tailnet here; the viewer listens on port $YIPENG_VIEW o
    | f this machine only"
```

## `ws/src/yipeng_tuktuk/yipeng_tuktuk/wheels.py`

ล้อที่โกหกทีละนิด (บทที่ 3, 8) · 29 บรรทัด

```python
"""What the wheels believe. A real tuk-tuk does not know where it is: it counts turns of the rear wh
    | eels and reads the angle of the fork, and both are a little wrong.
Numbers only, no ROS. The faults: tyres that are not as large as in the book, a fork that is not qui
    | te straight, and slip that differs from metre to metre."""
import math
import numpy as np
from .body import AXLE, BASE


class Wheels:
    def __init__(self, x, y, yaw, size=.01, fork=math.radians(.1), slip=.004, turn=.002, seed=1, boo
    | k_size=0., book_fork=0.):
        """size: the way is counted this much too long; fork: radians the fork stands off; slip: met
    | res, turn: radians of chance after one metre.
        book_size, book_fork: what somebody with a tape measure has found out about size and fork (n
    | av/calibrate.py); it is taken off again."""
        self.size, self.fork, self.slip, self.turn, self.rng = size, fork, slip, turn, np.random.def
    | ault_rng(seed)
        self.book_size, self.book_fork = book_size, book_fork; self.true = (x, y, yaw); self.x, self
    | .y, self.yaw = x, y, yaw   # once, at the start, somebody says where it stands; so `odom` and 
    | the town agree there, and nowhere after
        self.way = 0.

    def jump(self, x, y, yaw): self.true = (x, y, yaw)   # somebody lifted it: the wheels did not tu
    | rn

    def step(self, x, y, yaw):
        """The body now stands at x, y, yaw of the true world. Returns where the wheels believe it i
    | s, in `odom`."""
        x0, y0, a0 = self.true; self.true = (x, y, yaw); da = math.remainder(yaw - a0, 2 * math.pi)
        dx, dy = (x - AXLE * math.cos(yaw)) - (x0 - AXLE * math.cos(a0)), (y - AXLE * math.sin(yaw))
    |  - (y0 - AXLE * math.sin(a0))   # the rear axle rolls, it does not slide sideways
        ds = dx * math.cos(a0 + da / 2) + dy * math.sin(a0 + da / 2)
        if ds == 0. and da == 0.: return self.x, self.y, self.yaw
        root = math.sqrt(abs(ds)); self.way += abs(ds)
        ds = ds * (1 + self.size) + self.rng.normal(0, self.slip) * root; da = da + ds * math.tan(se
    | lf.fork) / BASE + self.rng.normal(0, self.turn) * root
        ds /= 1 + self.book_size; da -= ds * math.tan(self.book_fork) / BASE
        rx, ry, mid = self.x - AXLE * math.cos(self.yaw), self.y - AXLE * math.sin(self.yaw), self.y
    | aw + da / 2; self.yaw = math.remainder(self.yaw + da, 2 * math.pi)
        self.x, self.y = rx + ds * math.cos(mid) + AXLE * math.cos(self.yaw), ry + ds * math.sin(mid
    | ) + AXLE * math.sin(self.yaw)
        return self.x, self.y, self.yaw
```

## `ws/src/yipeng_nav/yipeng_nav/judge.py`

กรรมการ (บทที่ 4) · 67 บรรทัด

```python
"""The judge: knows the truth, tells nobody who could use it, and measures.
In:  /tuktuk/vehicle (the true place) · /tf map -> base_link (where the tuk-tuk believes it is) · /o
    | dom (what the wheels alone would say)
Out: /judge/error (Float32, metres) · /judge/truth, /judge/believed, /judge/wheels (nav_msgs/Path, f
    | or the viewer) · <out>.csv, and <out>.json with the sums at the end"""
import json, math
import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry, Path
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import Float32
from tf2_ros import Buffer, TransformException, TransformListener
from yipeng_city.marks import KEPT, heading, pose
from yipeng_msgs.msg import VehicleArray


def sums(rows):
    """rows: t, truth x y yaw, believed x y yaw, wheels x y yaw. Metres and degrees."""
    a = np.asarray(rows, float).reshape(-1, 10)
    if not len(a): return dict(samples=0)
    way = float(np.hypot(*np.diff(a[:, 1:3], axis=0).T).sum()); out = dict(samples=len(a), seconds=f
    | loat(a[-1, 0] - a[0, 0]), way=way)
    for name, k in (('believed', 4), ('wheels', 7)):
        d = np.hypot(a[:, k] - a[:, 1], a[:, k + 1] - a[:, 2]); t = np.degrees(np.abs((a[:, k + 2] -
    |  a[:, 3] + np.pi) % (2 * np.pi) - np.pi))
        out[name] = dict(rms=float(np.sqrt((d ** 2).mean())), median=float(np.median(d)), p95=float(
    | np.percentile(d, 95)), most=float(d.max()), end=float(d[-1]), turn_rms=float(np.sqrt((t ** 2).
    | mean())), turn_most=float(t.max()))
    return out


class Judge(Node):
    def __init__(self):
        super().__init__('judge'); p = lambda n, d: self.declare_parameter(n, d).value
        self.out = p('out', '/out/judge'); self.rows, self.wait, self.wheels, self.missed = [], [], 
    | [], 0
        self.buffer = Buffer(); self.listener = TransformListener(self.buffer, self)
        self.error = self.create_publisher(Float32, '/judge/error', 10); self.lines = {n: self.creat
    | e_publisher(Path, f'/judge/{n}', KEPT) for n in ('truth', 'believed', 'wheels')}
        self.create_subscription(VehicleArray, '/tuktuk/vehicle', self.truth, 20); self.create_subsc
    | ription(Odometry, '/odom', self.odom, 50)
        self.create_timer(.1, self.compare); self.create_timer(1., self.draw); self.file = open(self
    | .out + '.csv', 'w'); self.file.write('t,x,y,yaw,bx,by,byaw,wx,wy,wyaw\n')

    def truth(self, m):
        t = Time.from_msg(m.header.stamp); v = m.vehicles[0].pose
        if not self.wait or (t - self.wait[-1][0]).nanoseconds > 9e7: self.wait.append((t, (v.positi
    | on.x, v.position.y, heading(v.orientation))))

    def odom(self, m): self.wheels = [*self.wheels[-100:], (Time.from_msg(m.header.stamp).nanosecond
    | s, (m.pose.pose.position.x, m.pose.pose.position.y, heading(m.pose.pose.orientation)))]

    def compare(self):
        now = self.get_clock().now()
        while self.wait and (now - self.wait[0][0]).nanoseconds > 5e8:   # half a second later every
    | body has spoken
            t, true = self.wait.pop(0)
            try: q = self.buffer.lookup_transform('map', 'base_link', t).transform
            except TransformException: self.missed += 1; continue
            w = min(self.wheels, key=lambda w: abs(w[0] - t.nanoseconds), default=None)
            if not w: continue
            row = (t.nanoseconds / 1e9, *true, q.translation.x, q.translation.y, heading(q.rotation)
    | , *w[1]); self.rows.append(row)
            self.file.write(','.join(f'{v:.4f}' for v in row) + '\n'); self.error.publish(Float32(da
    | ta=math.hypot(row[4] - row[1], row[5] - row[2])))

    def draw(self):
        for n, k in (('truth', 1), ('believed', 4), ('wheels', 7)):
            m = Path(); m.header.frame_id = 'map'; m.header.stamp = self.get_clock().now().to_msg()
            for r in self.rows[::max(1, len(self.rows) // 1500)]: q = PoseStamped(pose=pose(r[k], r[
    | k + 1], r[k + 2], .4)); q.header = m.header; m.poses.append(q)
            self.lines[n].publish(m)
        self.file.flush()
        with open(self.out + '.json', 'w') as f: json.dump(dict(sums(self.rows), missed=self.missed)
    | , f, indent=1)


def main():
    rclpy.init(); node = Judge()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
```

## `ws/src/yipeng_nav/launch/slam.launch.py`

เปิดงานวาดแผนที่ (บทที่ 5) · 26 บรรทัด

```python
"""The tuk-tuk draws its own map: ros2 launch yipeng_nav slam.launch.py
The wheels are crooked, nobody tells it where it is. The guide still drives, with the true place, as
    |  a driver who knows the town; slam_toolbox gets the scanner and the wheels, nothing else.
tour:=somphet,thaphae   where the driver goes            vehicles:=0   an empty town, or 90
out:=/out/slam          files of the judge               slam:=false   wheels only, for comparison
seed:= wheel_seed:=     which traffic, which tuk-tuk     config:=      another slam.yaml"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    start = '[806.0, -60.5, 3.1416]'
    args = dict(tour='', vehicles='0', out='/out/slam', slam='true', view='true', seed='1', wheel_se
    | ed='1', book_size='0.0', book_fork='0.0', start=start, config=PathJoinSubstitution([FindPackag
    | eShare('yipeng_nav'), 'config', 'slam.yaml']))
    v = {k: LaunchConfiguration(k) for k in args}
    return LaunchDescription([
        *(DeclareLaunchArgument(k, default_value=d) for k, d in args.items()),
        IncludeLaunchDescription(PathJoinSubstitution([FindPackageShare('yipeng_bringup'), 'launch',
    |  'town.launch.py']),
                                 launch_arguments=dict(knows='false', lidar='false', drone='home', *
    | *{k: v[k] for k in ('tour', 'vehicles', 'view', 'seed', 'wheel_seed', 'book_size', 'book_fork'
    | , 'start')}).items()),
        IncludeLaunchDescription(PathJoinSubstitution([FindPackageShare('slam_toolbox'), 'launch', '
    | online_async_launch.py']), condition=IfCondition(v['slam']),
                                 launch_arguments=dict(slam_params_file=v['config'], use_sim_time='f
    | alse').items()),
        Node(package='yipeng_nav', executable='judge', output='screen', parameters=[dict(out=Paramet
    | erValue(v['out'], value_type=str))]),
    ])
```

## `ws/src/yipeng_nav/config/slam.yaml`

ค่าตั้งของ slam_toolbox สำหรับถนน (บทที่ 6) · 46 บรรทัด

```yaml
# slam_toolbox for a tuk-tuk in a town, not for a vacuum cleaner in a living room. What differs from
    |  the defaults says why.
slam_toolbox:
  ros__parameters:
    mode: mapping
    odom_frame: odom
    map_frame: map
    base_frame: base_link
    scan_topic: /scan
    map_name: /slam/map              # /map is the true town of yipeng_city
    use_map_saver: true
    resolution: 0.2                  # the wings of Tha Phae Gate stand 4.2 m apart, a tuk-tuk is 1.
    | 5 m wide
    max_laser_range: 29.5            # the scanner ends at 30 m and says inf beyond
    minimum_time_interval: 0.1       # every scan may count: at 5 m/s half a second is 2.5 m
    minimum_travel_distance: 1.0
    minimum_travel_heading: 0.1
    transform_publish_period: 0.05
    transform_timeout: 0.2
    map_update_interval: 5.0
    tf_buffer_duration: 30.0
    throttle_scans: 1
    scan_buffer_size: 40
    scan_buffer_maximum_scan_distance: 40.0
    link_match_minimum_response_fine: 0.1
    link_scan_maximum_distance: 4.0
    correlation_search_space_dimension: 0.8
    correlation_search_space_resolution: 0.02
    correlation_search_space_smear_deviation: 0.06
    do_loop_closing: true
    loop_search_maximum_distance: 25.0   # after a kilometre the wheels are far off
    loop_match_minimum_chain_size: 10
    loop_match_maximum_variance_coarse: 3.0
    loop_match_minimum_response_coarse: 0.35
    loop_match_minimum_response_fine: 0.45
    loop_search_space_dimension: 30.0
    loop_search_space_resolution: 0.1
    loop_search_space_smear_deviation: 0.1
    distance_variance_penalty: 0.5
    angle_variance_penalty: 1.0
    use_scan_matching: true
    use_scan_barycenter: true
    solver_plugin: solver_plugins::CeresSolver
    ceres_linear_solver: SPARSE_NORMAL_CHOLESKY
    ceres_preconditioner: SCHUR_JACOBI
    ceres_trust_strategy: LEVENBERG_MARQUARDT
    ceres_dogleg_type: TRADITIONAL_DOGLEG
    ceres_loss_function: None
```

## `nav/slam.sh`

ขับวาดแผนที่หนึ่งรอบ (บทที่ 5, 7) · 10 บรรทัด

```bash
#!/bin/bash
# nav/slam.sh <name> <seconds> [launch arguments ...]   one mapping ride in a container of its own; 
    | at the end it saves the map and the pose graph, and stops
# out/nav/<name>/: judge.csv judge.json map.pgm map.yaml graph.posegraph graph.data log.txt
here=$(cd "$(dirname "$0")/.." && pwd); name=$1; secs=$2; shift 2; o=$here/out/nav/$name; mkdir -p "
    | $o"; export IMAGE=yipeng-ros2-nav NAME=yipeng2-$name CPUS=${CPUS:-3}
"$here/docker/ros.sh" ros2 launch yipeng_nav slam.launch.py view:=false out:=/out/nav/$name/judge "$
    | @" > "$o/log.txt" 2>&1 & pid=$!
trap 'docker stop -t 5 $NAME >/dev/null 2>&1' EXIT
for ((i = 0; i < secs; i += 2)); do sleep 2; kill -0 $pid 2>/dev/null || { echo "$name ended early";
    |  tail -5 "$o/log.txt"; exit 1; }; done
docker exec $NAME bash -c "source /opt/ros/lyrical/setup.bash; ros2 run nav2_map_server map_saver_cl
    | i -t /slam/map -f /out/nav/$name/map --ros-args -p save_map_timeout:=20.0; ros2 service call /
    | slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph '{filename: /out/nav/$name/grap
    | h}'" >> "$o/log.txt" 2>&1
"$here/docker/ros.sh" python3 /nav/tidy.py /out/nav/$name
cat "$o/judge.json"; ls -la "$o"
```

## `nav/calibrate.py`

ตลับเมตร (บทที่ 8) · 11 บรรทัด

```python
"""python3 nav/calibrate.py <judge.csv> [metres]   a tape measure and a compass: how far did it real
    | ly go, how far do the wheels say, and how much did the wheels turn that nobody turned?
Uses only the first metres of a ride (default 300), the way one would do it on a car park. Prints th
    | e launch arguments."""
import csv, math, sys
import numpy as np
BASE = 2.08
a = np.array([[float(v) for v in r] for r in list(csv.reader(open(sys.argv[1])))[1:]]); far = float(
    | sys.argv[2]) if len(sys.argv) > 2 else 300.
way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a[:, 1:3], axis=0).T))]); a = a[way <= far]; 
    | real = way[way <= far][-1]
says = np.hypot(*np.diff(a[:, 7:9], axis=0).T).sum(); size = says / real - 1
turn = np.unwrap(a[:, 9] - a[:, 3]); turn = turn[-1] - turn[0]; fork = math.degrees(math.atan(turn /
    |  says * BASE))
print(f'{real:.1f} m by tape, {says:.1f} m by the wheels: they count {size:+.2%}. The wheels also cl
    | aim a turn of {math.degrees(turn):+.1f} degrees that never was: the fork stands {fork:+.3f} de
    | grees off.')
print(f'book_size:={size:.4f} book_fork:={fork:.4f}')
```

## `ws/src/yipeng_nav/launch/nav.launch.py`

เปิดครอบครัว Nav2 (บทที่ 9, 10) · 37 บรรทัด

```python
"""The tuk-tuk finds its way with Nav2 on a map it drew itself: ros2 launch yipeng_nav nav.launch.py
    |  map:=/out/nav/loop-ours/map.yaml
keepout:=<mask>.yaml   where it must not go though the scanner sees nothing there (the moat); none: 
    | no such mask
graph:=<lanes>.geojson the lanes of the town (nav/lanes.py); then `rides:=somphet+lanes` drives wher
    | e the traffic drives
tour:=somphet,...      a survey: the guide drives, with the true place; Nav2 only says where it beli
    | eves to be (nav/bend.py)
places:=<places>.json  kerbs on this very map (nav/bend.py) instead of the true ones
vehicles:=0            or 90                    rides:=thaphae,somphet   goals, one after the other;
    |  empty: it waits for /goal_pose
config:=               another nav.yaml         out:=/out/nav/nav        files of the judge and of t
    | he rides"""
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

ARGS = dict(map='', keepout='none', vehicles='0', rides='', out='/out/nav/nav', view='true', seed='1
    | ', wheel_seed='2', book_size='0.0', book_fork='0.0', start='[806.0, -60.5, 3.1416]', config=''
    | , tree='', graph='', lidar='true', tour='', places='', stop='false')


def nodes(context):
    a = {k: context.launch_configurations[k] for k in ARGS}; share = Path(get_package_share_director
    | y('yipeng_nav')); config = a['config'] or str(share / 'config/nav.yaml'); tree = a['tree'] or 
    | str(share / 'trees/tuktuk.xml')
    x, y, yaw = eval(a['start'], {}); import math; r = .88   # where the rear axle stands when the m
    | iddle stands at x, y
    n = lambda package, name, extra={}, exe=None, **k: Node(package=package, executable=exe or name,
    |  name=name, output='screen', parameters=[config, extra], **k)
    managed = ['map_server', 'amcl', 'planner_server', 'controller_server', 'behavior_server', 'bt_n
    | avigator']
    town = IncludeLaunchDescription(PythonLaunchDescriptionSource(str(Path(get_package_share_directo
    | ry('yipeng_bringup')) / 'launch/town.launch.py')),
                                    launch_arguments=dict(knows='false', lidar=a['lidar'], drone='ho
    | me', tour=a['tour'], **{k: a[k] for k in ('vehicles', 'view', 'seed', 'wheel_seed', 'book_size
    | ', 'book_fork', 'start')}).items())
    out = [town, n('nav2_map_server', 'map_server', dict(yaml_filename=a['map'])),
           n('nav2_amcl', 'amcl', {'initial_pose.x': x - r * math.cos(yaw), 'initial_pose.y': y - r 
    | * math.sin(yaw), 'initial_pose.yaw': yaw}),
           n('nav2_planner', 'planner_server'), n('nav2_controller', 'controller_server'), n('nav2_b
    | ehaviors', 'behavior_server'), n('nav2_bt_navigator', 'bt_navigator', dict(default_nav_to_pose
    | _bt_xml=tree))]
    if a['graph']: out += [n('nav2_route', 'route_server', dict(graph_filepath=a['graph']))]; manage
    | d[-1:-1] = ['route_server']
    if a['keepout'] != 'none':
        out += [n('nav2_map_server', 'keepout_mask_server', dict(yaml_filename=a['keepout']), 'map_s
    | erver'), n('nav2_map_server', 'keepout_info_server', exe='costmap_filter_info_server')]; manag
    | ed = ['map_server', 'keepout_mask_server', 'keepout_info_server', *managed[1:]]
    out += [Node(package='nav2_lifecycle_manager', executable='lifecycle_manager', name='lifecycle_m
    | anager', output='screen', parameters=[dict(autostart=True, node_names=managed, bond_timeout=20
    | .)]),
            Node(package='yipeng_nav', executable='judge', output='screen', parameters=[dict(out=a['
    | out'] + '-judge')])]
    if a['rides']: out.append(Node(package='yipeng_nav', executable='ride', output='screen', paramet
    | ers=[dict(rides=a['rides'], places=a['places'], out=a['out'] + '-rides.json')], on_exit=Shutdo
    | wn() if a['stop'] == 'true' else None))
    return out


def generate_launch_description(): return LaunchDescription([*(DeclareLaunchArgument(k, default_valu
    | e=d) for k, d in ARGS.items()), OpaqueFunction(function=nodes)])
```

## `ws/src/yipeng_nav/config/nav.yaml`

ค่าตั้งทั้งหมดของ Nav2 (บทที่ 9 ถึง 14) · 182 บรรทัด

```yaml
# Nav2 for a tuk-tuk: three wheels, 3.3 m long, cannot turn on the spot. Numbers come from yipeng_tu
    | ktuk/body.py. Whatever is not here is a default of Nav2 1.5.4.
# Its base is the rear axle: that is the point which never slides sideways, and what a pure pursuit 
    | wants to steer.
amcl:
  ros__parameters:
    base_frame_id: rear_axle
    odom_frame_id: odom
    global_frame_id: map
    scan_topic: /scan
    map_topic: /nav/map
    robot_model_type: nav2_amcl::DifferentialMotionModel
    alpha1: 0.05                   # turning adds this much doubt about the turn
    alpha2: 0.002                  # driving, about the turn (radians^2 for a metre^2)
    alpha3: 0.03                   # driving, about the way
    alpha4: 0.01                   # turning, about the way
    laser_model_type: likelihood_field
    laser_likelihood_max_dist: 4.0
    laser_max_range: 29.5
    max_beams: 120
    max_particles: 4000
    min_particles: 800
    sigma_hit: 0.3
    z_hit: 0.8
    z_rand: 0.2
    update_min_d: 0.5
    update_min_a: 0.05
    transform_tolerance: 0.5
    save_pose_rate: 0.5
    set_initial_pose: true         # told once, where it starts; nav.launch.py fills it in
map_server:
  ros__parameters: {topic_name: /nav/map, frame_id: map}
keepout_mask_server:
  ros__parameters: {topic_name: /nav/keepout_mask, frame_id: map}
keepout_info_server:
  ros__parameters: {type: 0, filter_info_topic: /nav/keepout_info, mask_topic: /nav/keepout_mask, ba
    | se: 0.0, multiplier: 1.0}
planner_server:
  ros__parameters:
    planner_plugins: [GridBased]
    expected_planner_frequency: 1.0
    costmap_update_timeout: 2.0
    GridBased:
      plugin: nav2_smac_planner::SmacPlannerHybrid
      motion_model_for_search: REEDS_SHEPP   # it may back up
      minimum_turning_radius: 3.2            # the fork ends at 2.47 m; a little is kept for steerin
    | g
      angle_quantization_bins: 72
      tolerance: 0.5
      allow_unknown: false                   # what it has not seen it does not drive on
      downsample_costmap: false
      max_iterations: 2000000
      max_on_approach_iterations: 2000
      max_planning_time: 8.0
      analytic_expansion_ratio: 3.5
      analytic_expansion_max_length: 12.0
      reverse_penalty: 3.0
      change_penalty: 0.5
      non_straight_penalty: 1.2
      cost_penalty: 2.0
      retrospective_penalty: 0.015
      lookup_table_size: 20.0
      cache_obstacle_heuristic: false
      smooth_path: true
controller_server:
  ros__parameters:
    controller_frequency: 20.0
    odom_topic: /odom
    failure_tolerance: 1.0
    enable_stamped_cmd_vel: false
    progress_checker_plugins: [progress_checker]
    goal_checker_plugins: [general_goal_checker]
    path_handler_plugins: [PathHandler]
    controller_plugins: [FollowPath]
    progress_checker: {plugin: nav2_controller::SimpleProgressChecker, required_movement_radius: 0.5
    | , movement_time_allowance: 15.0}
    general_goal_checker: {plugin: nav2_controller::SimpleGoalChecker, stateful: true, xy_goal_toler
    | ance: 0.8, yaw_goal_tolerance: 0.35, path_length_tolerance: 3.0}
    PathHandler: {plugin: nav2_controller::FeasiblePathHandler, prune_distance: 12.0, enforce_path_i
    | nversion: true, inversion_xy_tolerance: 0.4, inversion_yaw_tolerance: 0.4}
    FollowPath:
      plugin: nav2_regulated_pure_pursuit_controller::RegulatedPurePursuitController
      max_linear_vel: 4.0
      min_linear_vel: -1.5
      max_angular_vel: 1.2
      min_angular_vel: -1.2
      max_linear_accel: 1.9
      max_linear_decel: -3.0
      max_angular_accel: 3.0
      max_angular_decel: -3.0
      use_velocity_scaled_lookahead_dist: true
      lookahead_time: 0.9
      min_lookahead_dist: 1.3
      max_lookahead_dist: 6.0
      use_rotate_to_heading: false           # it cannot
      allow_reversing: true
      use_regulated_linear_velocity_scaling: true
      regulated_linear_scaling_min_radius: 9.0
      regulated_linear_scaling_min_speed: 1.0
      use_cost_regulated_linear_velocity_scaling: true
      cost_scaling_dist: 0.6
      cost_scaling_gain: 1.0
      min_approach_linear_velocity: 0.4
      approach_velocity_scaling_dist: 4.0
      use_collision_detection: true
      max_allowed_time_to_collision_up_to_carrot: 1.2
global_costmap:
  global_costmap:
    ros__parameters:
      global_frame: map
      robot_base_frame: rear_axle
      update_frequency: 1.0
      publish_frequency: 0.5
      resolution: 0.2
      track_unknown_space: true
      footprint: "[[2.53, 0.75], [2.53, -0.75], [-0.77, -0.75], [-0.77, 0.75]]"
      footprint_padding: 0.05
      plugins: [static_layer, obstacle_layer, keepout_filter, inflation_layer]   # the mask before t
    | he inflation: water gets a margin like a wall
      static_layer: {plugin: nav2_costmap_2d::StaticLayer, map_topic: /nav/map, map_subscribe_transi
    | ent_local: true}
      keepout_filter: {plugin: nav2_costmap_2d::KeepoutFilter, enabled: true, filter_info_topic: /na
    | v/keepout_info}
      obstacle_layer:
        plugin: nav2_costmap_2d::ObstacleLayer
        observation_sources: scan roof
        scan: {topic: /scan, data_type: LaserScan, marking: true, clearing: true, inf_is_valid: true
    | , max_obstacle_height: 2.0, obstacle_max_range: 20.0, raytrace_max_range: 25.0}
        roof: {topic: /lidar/points, data_type: PointCloud2, marking: true, clearing: true, min_obst
    | acle_height: 0.35, max_obstacle_height: 1.9, obstacle_min_range: 1.9, obstacle_max_range: 20.0
    | , raytrace_max_range: 25.0}   # all around, also behind
      inflation_layer: {plugin: nav2_costmap_2d::InflationLayer, inflation_radius: 3.0, cost_scaling
    | _factor: 1.5}
local_costmap:
  local_costmap:
    ros__parameters:
      global_frame: odom
      robot_base_frame: rear_axle
      rolling_window: true
      width: 30
      height: 30
      resolution: 0.15
      update_frequency: 10.0
      publish_frequency: 2.0
      footprint: "[[2.53, 0.75], [2.53, -0.75], [-0.77, -0.75], [-0.77, 0.75]]"
      footprint_padding: 0.05
      plugins: [obstacle_layer, keepout_filter, inflation_layer]
      keepout_filter: {plugin: nav2_costmap_2d::KeepoutFilter, enabled: true, filter_info_topic: /na
    | v/keepout_info}
      obstacle_layer:
        plugin: nav2_costmap_2d::ObstacleLayer
        observation_sources: scan roof
        scan: {topic: /scan, data_type: LaserScan, marking: true, clearing: true, inf_is_valid: true
    | , max_obstacle_height: 2.0, obstacle_max_range: 14.0, raytrace_max_range: 20.0}
        roof: {topic: /lidar/points, data_type: PointCloud2, marking: true, clearing: true, min_obst
    | acle_height: 0.35, max_obstacle_height: 1.9, obstacle_min_range: 1.9, obstacle_max_range: 14.0
    | , raytrace_max_range: 20.0}   # all around, also behind
      inflation_layer: {plugin: nav2_costmap_2d::InflationLayer, inflation_radius: 2.0, cost_scaling
    | _factor: 2.0}
smoother_server:
  ros__parameters:
    smoother_plugins: [route_smoother]
    route_smoother: {plugin: nav2_smoother::SimpleSmoother, tolerance: 1.0e-10, max_its: 1000, refin
    | ement_num: 3, enforce_path_inversion: true, do_refinement: true}
    costmap_topic: global_costmap/costmap_raw
    footprint_topic: global_costmap/published_footprint
    robot_base_frame: rear_axle
route_server:                      # only with graph:=, see nav/lanes.py
  ros__parameters:
    base_frame: rear_axle
    route_frame: map
    path_density: 0.2
    smooth_corners: true
    smoothing_radius: 3.2
    max_planning_time: 2.0
    edge_cost_functions: [DistanceScorer]
    DistanceScorer: {plugin: nav2_route::DistanceScorer}
    operations: [ReroutingService]
    ReroutingService: {plugin: nav2_route::ReroutingService}
behavior_server:
  ros__parameters:
    local_costmap_topic: local_costmap/costmap_raw
    global_costmap_topic: global_costmap/costmap_raw
    local_footprint_topic: local_costmap/published_footprint
    global_footprint_topic: global_costmap/published_footprint
    behavior_plugins: [backup, wait]         # no spin: three wheels cannot
    backup: {plugin: nav2_behaviors::BackUp, acceleration_limit: 1.5, deceleration_limit: -2.0, mini
    | mum_speed: 0.2}
    wait: {plugin: nav2_behaviors::Wait}
    local_frame: odom
    global_frame: map
    robot_base_frame: rear_axle
    transform_tolerance: 0.3
    enable_stamped_cmd_vel: false
bt_navigator:
  ros__parameters:
    global_frame: map
    robot_base_frame: rear_axle
    odom_topic: /odom
    default_server_timeout: 2000
    wait_for_service_timeout: 5000
    navigators: [navigate_to_pose]
    navigate_to_pose: {plugin: nav2_bt_navigator::NavigateToPoseNavigator}
```

## `ws/src/yipeng_nav/trees/tuktuk.xml`

ต้นไม้ของการขับอิสระ (บทที่ 11) · 30 บรรทัด

```xml
<!-- Nav2's navigate_to_pose_w_replanning_and_recovery.xml for something with three wheels: no spin,
    |  a longer way back, a fresh plan every two seconds. -->
<root BTCPP_format="4" main_tree_to_execute="Tuktuk">
  <BehaviorTree ID="Tuktuk">
    <RecoveryNode number_of_retries="8" name="NavigateRecovery">
      <PipelineSequence name="NavigateWithReplanning">
        <RateController hz="0.5">
          <RecoveryNode number_of_retries="1" name="ComputePathToPose">
            <ComputePathToPose goal="{goal}" path="{path}" planner_id="GridBased" error_code_id="{co
    | mpute_path_error_code}" error_msg="{compute_path_error_msg}"/>
            <ClearEntireCostmap name="ClearGlobal" service_name="global_costmap/clear_entirely_globa
    | l_costmap"/>
          </RecoveryNode>
        </RateController>
        <RecoveryNode number_of_retries="1" name="FollowPath">
          <FollowPath path="{path}" controller_id="FollowPath" goal_checker_id="general_goal_checker
    | " progress_checker_id="progress_checker" path_handler_id="PathHandler" error_code_id="{follow_
    | path_error_code}" error_msg="{follow_path_error_msg}"/>
          <ClearEntireCostmap name="ClearLocal" service_name="local_costmap/clear_entirely_local_cos
    | tmap"/>
        </RecoveryNode>
      </PipelineSequence>
      <ReactiveFallback name="Recovery">
        <GlobalUpdatedGoal/>
        <RoundRobin name="RecoveryActions">
          <Wait wait_duration="3.0"/>
          <BackUp backup_dist="2.0" backup_speed="0.6"/>
          <Sequence>
            <ClearEntireCostmap name="ClearLocalAgain" service_name="local_costmap/clear_entirely_lo
    | cal_costmap"/>
            <ClearEntireCostmap name="ClearGlobalAgain" service_name="global_costmap/clear_entirely_
    | global_costmap"/>
          </Sequence>
        </RoundRobin>
      </ReactiveFallback>
    </RecoveryNode>
  </BehaviorTree>
</root>
```

## `ws/src/yipeng_nav/trees/old_plan.xml`

ต้นไม้ที่ยึดแผนเก่า เก็บไว้เป็นบทเรียน (บทที่ 11) · 38 บรรทัด

```xml
<!-- Kept because it teaches something: this tree holds on to a plan as long as nothing stands on it
    | . Standing at the goal with the nose turned the wrong way,
     the plan is still free and already used up: "Resulting plan has 0 poses in it", for ever. tuktu
    | k.xml plans again instead. -->
<root BTCPP_format="4" main_tree_to_execute="TuktukOldPlan">
  <BehaviorTree ID="TuktukOldPlan">
    <RecoveryNode number_of_retries="8" name="NavigateRecovery">
      <PipelineSequence name="NavigateWithReplanning">
        <RateController hz="1.0">
          <RecoveryNode number_of_retries="1" name="ComputePathToPose">
            <Fallback>
              <ReactiveSequence name="TheOldPlanIsGood">
                <Inverter><GlobalUpdatedGoal/></Inverter>
                <TruncatePathLocal input_path="{path}" output_path="{remaining_path}" distance_forwa
    | rd="-1" distance_backward="0.0"/>
                <ValidatePath path="{remaining_path}"/>
              </ReactiveSequence>
              <ComputePathToPose goal="{goal}" path="{path}" planner_id="GridBased" error_code_id="{
    | compute_path_error_code}" error_msg="{compute_path_error_msg}"/>
            </Fallback>
            <ClearEntireCostmap name="ClearGlobal" service_name="global_costmap/clear_entirely_globa
    | l_costmap"/>
          </RecoveryNode>
        </RateController>
        <RecoveryNode number_of_retries="1" name="FollowPath">
          <FollowPath path="{path}" controller_id="FollowPath" goal_checker_id="general_goal_checker
    | " progress_checker_id="progress_checker" path_handler_id="PathHandler" error_code_id="{follow_
    | path_error_code}" error_msg="{follow_path_error_msg}"/>
          <ClearEntireCostmap name="ClearLocal" service_name="local_costmap/clear_entirely_local_cos
    | tmap"/>
        </RecoveryNode>
      </PipelineSequence>
      <ReactiveFallback name="Recovery">
        <GlobalUpdatedGoal/>
        <RoundRobin name="RecoveryActions">
          <Wait wait_duration="3.0"/>
          <BackUp backup_dist="2.0" backup_speed="0.6"/>
          <Sequence>
            <ClearEntireCostmap name="ClearLocalAgain" service_name="local_costmap/clear_entirely_lo
    | cal_costmap"/>
            <ClearEntireCostmap name="ClearGlobalAgain" service_name="global_costmap/clear_entirely_
    | global_costmap"/>
          </Sequence>
        </RoundRobin>
      </ReactiveFallback>
    </RecoveryNode>
  </BehaviorTree>
</root>
```

## `ws/src/yipeng_nav/trees/lanes.xml`

ต้นไม้ของการขับตามเลน (บทที่ 14, 16) · 85 บรรทัด

```xml
<!-- Nav2's navigate_on_route_graph_w_recovery.xml: along the lanes (Route Server), with the Hybrid-
    | A* only for the first and the last metres.
     Changed: which places count as near enough for a tuk-tuk of 3.3 m, and how far it backs up. -->

<root BTCPP_format="4" main_tree_to_execute="TuktukOnLanes">
  <BehaviorTree ID="TuktukOnLanes">
    <RecoveryNode number_of_retries="15" name="NavigateRecovery">
      <PipelineSequence name="NavigateWithReplanning">
        <ControllerSelector selected_controller="{selected_controller}" default_controller="FollowPa
    | th" topic_name="controller_selector"/>
        <PlannerSelector selected_planner="{selected_planner}" default_planner="GridBased" topic_nam
    | e="planner_selector"/>
        <RecoveryNode number_of_retries="1" name="ComputeRoute">
          <RateController hz="0.5" name="ComputeRouteRateController">
              <Fallback>
                <!-- Compute a new route if a new goal is found or the path is no longer valid -->
                <ReactiveSequence>
                  <Inverter>
                    <GlobalUpdatedGoal/>
                  </Inverter>
                  <ValidatePath path="{path}"/> <!-- Base it on the complete connected 'path', not s
    | imply the 'route_path' -->
                </ReactiveSequence>
                <Sequence name="ComputeAndSmoothRoute">
                  <!-- Compute the route -->
                  <ComputeRoute goal="{goal}" path="{route_path}" route="{route}" use_poses="true" e
    | rror_code_id="{compute_route_error_code}" error_msg="{compute_route_error_msg}"/>

                  <!-- First metres: onto the lane. Near enough already is fine, not a failure (in t
    | he tree it comes from, it ends the ride). -->
                  <Fallback>
                    <Sequence>
                      <GetCurrentPose current_pose="{current_pose}"/>
                      <GetPoseFromPath path="{route_path}" index="0" pose="{route_start_pose}"/>
                      <ArePosesNear ref_pose="{current_pose}" target_pose="{route_start_pose}" toler
    | ance="0.6"/>
                    </Sequence>
                    <Sequence>
                      <ComputePathToPose goal="{route_start_pose}" path="{first_mile_path}" planner_
    | id="{selected_planner}" error_code_id="{compute_path_error_code}" error_msg="{compute_path_err
    | or_msg}"/>
                      <ConcatenatePaths input_path1="{first_mile_path}" input_path2="{route_path}" o
    | utput_path="{route_path}"/>
                    </Sequence>
                  </Fallback>
                  <!-- Last metres: from the lane to the kerb. -->
                  <Fallback>
                    <Sequence>
                      <GetPoseFromPath path="{route_path}" index="-1" pose="{route_end_pose}"/>
                      <ArePosesNear ref_pose="{goal}" target_pose="{route_end_pose}" tolerance="0.6"
    | />
                    </Sequence>
                    <Sequence>
                      <ComputePathToPose start="{route_end_pose}" goal="{goal}" path="{last_mile_pat
    | h}" planner_id="{selected_planner}" error_code_id="{compute_path_error_code}" error_msg="{comp
    | ute_path_error_msg}"/>
                      <ConcatenatePaths input_path1="{route_path}" input_path2="{last_mile_path}" ou
    | tput_path="{route_path}"/>
                    </Sequence>
                  </Fallback>

                  <!-- Nothing smooths it any more: the smoother server of Nav2 1.5.4 crashed on a r
    | oute of 147 nodes. The lanes are round already. -->
                  <TruncatePath distance="0.05" input_path="{route_path}" output_path="{path}"/>
                </Sequence>
              </Fallback>
            </RateController>
          <Sequence>
            <Fallback>
              <WouldARouteRecoveryHelp error_code="{compute_route_error_code}"/>
              <WouldAPlannerRecoveryHelp error_code="{compute_path_error_code}"/>
            </Fallback>
            <ClearEntireCostmap name="ClearGlobalCostmap-Context" service_name="global_costmap/clear
    | _entirely_global_costmap"/>
          </Sequence>
        </RecoveryNode>
        <RecoveryNode number_of_retries="1" name="FollowPath">
          <FollowPath path="{path}" controller_id="{selected_controller}" error_code_id="{follow_pat
    | h_error_code}" error_msg="{follow_path_error_msg}" tracking_feedback="{tracking_feedback}"/>
          <Sequence>
            <WouldAControllerRecoveryHelp error_code="{follow_path_error_code}"/>
            <ClearEntireCostmap name="ClearLocalCostmap-Context" service_name="local_costmap/clear_e
    | ntirely_local_costmap"/>
          </Sequence>
        </RecoveryNode>
      </PipelineSequence>
      <!-- Somebody stands where it wants to go, or there is no way just now: wait and look again. T
    | he tree this comes from asks first whether a recovery would help,
           reads the wrong error code there (that of the route, not that of the path) and gives the 
    | ride up. -->
      <ReactiveFallback name="Recovery">
        <GoalUpdated/>
        <RoundRobin name="RecoveryActions">
          <Wait wait_duration="3.0"/>
          <Sequence name="ClearingActions">
            <ClearEntireCostmap name="ClearLocalCostmap-Subtree" service_name="local_costmap/clear_e
    | ntirely_local_costmap"/>
            <ClearEntireCostmap name="ClearGlobalCostmap-Subtree" service_name="global_costmap/clear
    | _entirely_global_costmap"/>
            <Wait wait_duration="3.0"/>
          </Sequence>
          <BackUp backup_dist="2.0" backup_speed="0.6"/>
        </RoundRobin>
      </ReactiveFallback>
    </RecoveryNode>
  </BehaviorTree>
</root>
```

## `nav/keepout.py`

เขตห้ามเข้าบนน้ำ (บทที่ 12) · 26 บรรทัด

```python
"""python3 /nav/keepout.py <map.yaml> <out name> [margin] [another water.json]   a mask of the size 
    | of a map: black where there is water. The scanner sees nothing on the moat, so its map says "f
    | ree".
The water comes from the open map data of the town, as somebody would draw it in who has looked at a
    |  town map.
Everywhere else the mask says "unknown" (grey, 205), never "free": the KeepoutFilter of Nav2 writes 
    | whatever the mask knows over what the map does not know, and a white mask
turned 90 % of the town from unknown into free."""
import json, sys
from pathlib import Path
import numpy as np

rings = json.loads(Path(sys.argv[4] if len(sys.argv) > 4 else '/ws/src/yipeng_city/data/water.json')
    | .read_text())['rings']
src, out = Path(sys.argv[1]), Path(sys.argv[2]); margin = float(sys.argv[3]) if len(sys.argv) > 3 el
    | se .3
info = dict(l.split(':', 1) for l in src.read_text().splitlines() if ':' in l); res = float(info['re
    | solution']); x0, y0, _ = json.loads(info['origin'])
with open(src.with_name(info['image'].strip()), 'rb') as f:
    assert f.readline().strip() == b'P5'; line = f.readline()
    while line.startswith(b'#'): line = f.readline()
    w, h = map(int, line.split())
X = x0 + (np.arange(w) + .5) * res; wet = np.zeros((h, w), bool)
for ring in rings:
    p = np.asarray(ring, float).reshape(-1, 2); q = np.roll(p, -1, 0)
    if p[:, 0].max() < x0 or p[:, 0].min() > x0 + w * res or p[:, 1].max() < y0 or p[:, 1].min() > y
    | 0 + h * res: continue
    for j in range(h):   # row by row: how many edges lie to the left
        y = y0 + (j + .5) * res; on = (p[:, 1] > y) != (q[:, 1] > y)
        if on.any(): a, b = p[on], q[on]; wet[j] ^= (np.sort(a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[
    | :, 0]) / (b[:, 1] - a[:, 1]))[:, None] < X[None]).sum(0) % 2 == 1
for _ in range(round(margin / res)): wet = wet | np.roll(wet, 1, 0) | np.roll(wet, -1, 0) | np.roll(
    | wet, 1, 1) | np.roll(wet, -1, 1)
out.with_suffix('.pgm').write_bytes(b'P5\n%d %d\n255\n' % (w, h) + np.where(wet[::-1], 0, 205).astyp
    | e(np.uint8).tobytes())
out.with_suffix('.yaml').write_text(f'image: {out.name}.pgm\nmode: trinary\nresolution: {res}\norigi
    | n: [{x0}, {y0}, 0]\nnegate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n')
print(f'{w} x {h} cells, {wet.mean():.1%} of them water')
```

## `nav/water.py`

ถาม costmap เรื่องน้ำ (บทที่ 12) · 8 บรรทัด

```python
"""python3 nav/water.py <look.npz> [keepout.yaml]   what does the map of Nav2 say about the water: f
    | ree, unknown or forbidden? look.npz comes from nav/look.py. Needs numpy and pillow."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
d = np.load(sys.argv[1]); f = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent / 'ma
    | ps/oldtown/keepout.yaml'); info = dict(l.split(':', 1) for l in f.read_text().splitlines() if 
    | ':' in l)
wet = np.array(Image.open(f.with_name(info['image'].strip())).convert('L'))[::-1] < 100; cost = d['g
    | lobal']; assert wet.shape == cost.shape, (wet.shape, cost.shape); a = .04
for name, k in (('free, it would drive there', (cost >= 0) & (cost < 99)), ('unknown, it would not',
    |  cost < 0), ('forbidden or too close', cost >= 99)): print(f'{(wet & k).sum() * a:7.0f} m2 of 
    | water: {name}')
```

## `nav/look.py`

เก็บภาพที่ Nav2 เห็นตอนนี้ (บทที่ 12) · 22 บรรทัด

```python
"""python3 /nav/look.py <out.npz>   keeps one picture of what Nav2 sees right now: both costmaps, th
    | e plan, the place. Run it inside a running container (docker exec)."""
import sys, time
import numpy as np, rclpy
from nav_msgs.msg import OccupancyGrid, Path
from rclpy.node import Node
from tf2_ros import Buffer, TransformListener
from yipeng_city.marks import KEPT, heading

rclpy.init(); n = Node('look'); got = {}; b = Buffer(); l = TransformListener(b, n)
def grid(name): return lambda m: got.__setitem__(name, (np.array(m.data, np.int8).reshape(m.info.hei
    | ght, m.info.width), [m.info.origin.position.x, m.info.origin.position.y, m.info.resolution]))
for t in ('local', 'global'): n.create_subscription(OccupancyGrid, f'/{t}_costmap/costmap', grid(t),
    |  KEPT)
n.create_subscription(Path, '/plan', lambda m: got.__setitem__('plan', np.array([(p.pose.position.x,
    |  p.pose.position.y, heading(p.pose.orientation)) for p in m.poses])), 5)
end = time.monotonic() + 12
while time.monotonic() < end and not {'local', 'global', 'plan'} <= set(got): rclpy.spin_once(n, tim
    | eout_sec=.1)
out = {}
for k, v in got.items():
    if k == 'plan': out['plan'] = v
    else: out[k], out[k + '_at'] = v
for a in ('map', 'odom'):
    while not b.can_transform(a, 'rear_axle', rclpy.time.Time()): rclpy.spin_once(n, timeout_sec=.1)
    q = b.lookup_transform(a, 'rear_axle', rclpy.time.Time()).transform; out['in_' + a] = [q.transla
    | tion.x, q.translation.y, heading(q.rotation)]
np.savez_compressed(sys.argv[1], **out); print({k: np.shape(v) for k, v in out.items()})
```

## `nav/lanes.py`

เลนเป็นกราฟ (บทที่ 14) · 66 บรรทัด

```python
"""python3 nav/lanes.py <out.geojson> [x0 y0 x1 y1]   the lanes of the town as a graph for the Route
    |  Server of Nav2: nodes along every lane, edges only the way the traffic goes.
Out of the open street data (OpenStreetMap), the same lanes the cars of yipeng_traffic drive. The bo
    | x: which part of the town. Needs numpy, no ROS."""
import json, math, sys
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parent.parent / 'ws/src'; src = root if root.is_dir() else Path('/ws
    | /src')
for p in ('yipeng_city', 'yipeng_traffic'): sys.path.insert(0, str(src / p))
from yipeng_city.town import Town
from yipeng_traffic.sim import Traffic

EVERY, BENT = 12., math.radians(9)   # a node at least every 12 m, and wherever the line has turned 
    | by 9 degrees


def corners(p):
    """The points of a line one needs to draw it again."""
    keep, last = [0], None
    for i in range(1, len(p) - 1):
        a, b = p[i] - p[keep[-1]], p[i + 1] - p[i]; turn = abs(math.remainder(math.atan2(b[1], b[0])
    |  - math.atan2(a[1], a[0]), 2 * math.pi))
        if math.hypot(*a) > EVERY or (turn > BENT and math.hypot(*a) > 1.5): keep.append(i)
    return [*keep, len(p) - 1]


def graph(town, box=None, only=None):
    net = Traffic(town.roads, town.vehicles, 0, walls=town.walls); nodes, edges, ends, mine = [], []
    | , {}, {}
    inside = lambda p: (box is None or (box[0] < p[0] < box[2] and box[1] < p[1] < box[3])) and (onl
    | y is None or only(p))
    def node(p): nodes.append((round(float(p[0]), 2), round(float(p[1]), 2))); return len(nodes) - 1
    for t in net.lanes:
        if not all(inside(p) for p in (t.p[0], t.p[len(t.p) // 2], t.p[-1])): continue
        ids = [node(t.p[i]) for i in corners(t.p)]; mine[t] = ids; ends[t] = (ids[0], ids[-1]); edge
    | s += [(a, b, float(max(t.cap))) for a, b in zip(ids, ids[1:])]
    for t in ends:
        for q in t.turns:
            if q.to not in ends: continue
            ids = [ends[t][1], *(node(q.p[i]) for i in corners(q.p)[1:-1]), ends[q.to][0]]; edges +=
    |  [(a, b, float(max(q.cap))) for a, b in zip(ids, ids[1:])]
        for s in t.sisters:   # to the lane beside it, on a long slant
            if s is t or s not in mine or abs(s.lane - t.lane) != 1: continue
            P = np.array([nodes[i] for i in mine[s]])
            for a in mine[t][:-1]:
                d = P - nodes[a]; along = d @ np.array(t.way(False)); ok = np.flatnonzero((along > 1
    | 4) & (along < 30))
                if len(ok): edges.append((a, mine[s][int(ok[0])], float(max(t.cap))))
    return nodes, edges


def alive(nodes, edges):
    """Without the dead ends: only what still leads into the largest round trip of the graph. A box 
    | cuts lanes off, and whoever starts at such an end gets nowhere."""
    out, back = [[] for _ in nodes], [[] for _ in nodes]
    for a, b, _ in edges: out[a].append(b); back[b].append(a)
    def reach(start, to):
        seen, todo = {start}, [start]
        while todo:
            for n in to[todo.pop()]:
                if n not in seen: seen.add(n); todo.append(n)
        return seen
    left, best = set(range(len(nodes))), set()
    while left and len(left) > len(best):
        n = min(left); both = reach(n, out) & reach(n, back); best = max(best, both, key=len); left 
    | -= both
    keep = sorted(reach(next(iter(best)), back)); new = {o: i for i, o in enumerate(keep)}
    return [nodes[i] for i in keep], [(new[a], new[b], v) for a, b, v in edges if a in new and b in 
    | new]


def write(file, nodes, edges):
    features = [dict(type='Feature', properties=dict(id=i, frame='map'), geometry=dict(type='Point',
    |  coordinates=p)) for i, p in enumerate(nodes)]
    features += [dict(type='Feature', properties=dict(id=len(nodes) + i, startid=a, endid=b, overrid
    | able=True), geometry=dict(type='MultiLineString', coordinates=[[nodes[a], nodes[b]]])) for i, 
    | (a, b, v) in enumerate(edges)]
    Path(file).write_text(json.dumps(dict(type='FeatureCollection', name='lanes', credit='© OpenStre
    | etMap contributors (ODbL)', features=features))); print(f'{len(nodes)} nodes, {len(edges)} edg
    | es')


if __name__ == '__main__': write(sys.argv[1], *alive(*graph(Town(src / 'yipeng_city/data'), list(map
    | (float, sys.argv[2:6])) or None)))
```

## `nav/manners.py`

วัดมารยาทขับรถ (บทที่ 14) · 20 บรรทัด

```python
"""python3 nav/manners.py <judge.csv>   did it drive like somebody from here? Metres on a lane, metr
    | es against the traffic, and how close it came to the water. Needs numpy, no ROS."""
import csv, math, sys
from pathlib import Path
import numpy as np
src = Path(__file__).resolve().parent.parent / 'ws/src' if (Path(__file__).resolve().parent.parent /
    |  'ws/src').is_dir() else Path('/ws/src')
for p in ('yipeng_city', 'yipeng_traffic', 'yipeng_tuktuk', 'yipeng_guide'): sys.path.insert(0, str(
    | src / p))
from yipeng_city.town import Near, Town, into, room
from yipeng_guide.plan import Planner
town = Town(src / 'yipeng_city/data'); plan = Planner(town); shores = Near(town.shores); walls = Nea
    | r(town.walls)
for f in sys.argv[1:]:
    a = np.array([[float(v) for v in r] for r in list(csv.reader(open(f)))[1:]]); right = wrong = of
    | f = 0.; wet = dry = 99.
    for p, q in zip(a, a[1:]):
        d = math.hypot(q[1] - p[1], q[2] - p[2])
        if d < .02: continue
        h = plan.heading(q[1], q[2])
        if h is None: off += d
        elif math.cos(q[3] - h) < -.25: wrong += d
        else: right += d
        wet = min(wet, room(into(shores(q[1], q[2]), *q[1:4]), 3.3, 1.5)); dry = min(dry, room(into(
    | walls(q[1], q[2]), *q[1:4]), 3.3, 1.5))
    print(f'{f}: with the traffic {right:.0f} m, against it {wrong:.0f} m, beside the lanes {off:.0f
    | } m; closest to the water {wet:.2f} m, to a wall {dry:.2f} m')
```

## `nav/bend.py`

ดัดเมืองให้ตรงกับแผนที่ (บทที่ 15) · 33 บรรทัด

```python
"""python3 nav/bend.py <survey judge.csv> <map folder> <out folder> [x0 y0 x1 y1]   brings the true 
    | town onto a map that is a little bent.
A map somebody drew by driving is never quite where the town is. One survey ride says where every sp
    | ot of the street lies on that map (GPS there, localisation here); lanes,
water and kerbs are moved like the spots of the ride next to them. Writes lanes.geojson, keepout.pgm
    | /yaml, places.json. Needs numpy, no ROS."""
import csv, json, math, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lanes
from yipeng_city.town import Town


class Bend:
    def __init__(self, rows, near=6, every=2.):
        a = np.asarray(rows, float); keep = [0]
        for i in range(1, len(a)):
            if math.hypot(*(a[i, 1:3] - a[keep[-1], 1:3])) >= every: keep.append(i)
        self.a, self.near = a[keep], near

    def __call__(self, x, y, yaw=0.):
        """Where the true spot x, y lies on the map. A mean of the nearest spots of the ride, the ne
    | arer the heavier."""
        a = self.a; d = np.hypot(a[:, 1] - x, a[:, 2] - y); k = np.argsort(d)[:self.near]; w = 1 / (
    | d[k] + 1.); w /= w.sum()
        turn = float((w * np.array([math.remainder(v, 2 * math.pi) for v in a[k, 6] - a[k, 3]])).sum
    | ()); c, s = math.cos(turn), math.sin(turn); dx, dy = x - a[k, 1], y - a[k, 2]
        return float((w * (a[k, 4] + c * dx - s * dy)).sum()), float((w * (a[k, 5] + s * dx + c * dy
    | )).sum()), math.remainder(yaw + turn, 2 * math.pi)


if __name__ == '__main__':
    survey, folder, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); box = list(map(float, s
    | ys.argv[4:8])) or None; out.mkdir(parents=True, exist_ok=True)
    town = Town(lanes.src / 'yipeng_city/data'); bend = Bend([list(map(float, r)) for r in list(csv.
    | reader(open(survey)))[1:]]); near = lambda x, y: np.hypot(bend.a[:, 1] - x, bend.a[:, 2] - y).
    | min()
    nodes, edges = lanes.alive(*lanes.graph(town, box, only=lambda p: near(*p) < 60)); lanes.write(o
    | ut / 'lanes.geojson', [tuple(round(v, 2) for v in bend(*p)[:2]) for p in nodes], edges)
    rings = [[v for p in np.asarray(r, float).reshape(-1, 2) for v in bend(*p)[:2]] for r in town.re
    | ad('water.json')['rings']]; (out / 'water.json').write_text(json.dumps(dict(credit='© OpenStre
    | etMap contributors (ODbL)', rings=rings)))
    subprocess.run([sys.executable, str(Path(__file__).with_name('keepout.py')), str(folder / 'map.y
    | aml'), str(out / 'keepout'), '.3', str(out / 'water.json')], check=True)
    places = {k: dict(kerb=[round(v, 3) for v in bend(*p['kerb'])], off=round(math.hypot(*(np.array(
    | bend(*p['kerb'])[:2]) - p['kerb'][:2])), 2)) for k, p in town.places.items() if p.get('kerb') 
    | and near(*p['kerb'][:2]) < 15}
    (out / 'places.json').write_text(json.dumps(places, indent=1)); print(', '.join(f"{k} moves {v['
    | off']} m" for k, v in places.items()))
```

## `nav/survey.sh`

ขับสำรวจหนึ่งรอบ (บทที่ 15) · 6 บรรทัด

```bash
#!/bin/bash
# nav/survey.sh <name> <seconds> <map folder> <tour> [launch arguments ...]   the guide drives once 
    | along the streets of a finished map while AMCL says where it believes to be; then nav/bend.py
here=$(cd "$(dirname "$0")/.." && pwd); name=$1; secs=$2; map=$3; tour=$4; shift 4; o=$here/out/nav/
    | $name; mkdir -p "$o"; export IMAGE=yipeng-ros2-nav NAME=yipeng2-$name CPUS=${CPUS:-3}
timeout -s INT "$secs" "$here/docker/ros.sh" ros2 launch yipeng_nav nav.launch.py view:=false map:=/
    | out/nav/$map/map.yaml tour:=$tour lidar:=false out:=/out/nav/$name/nav "$@" > "$o/log.txt" 2>&
    | 1; docker stop -t 5 $NAME >/dev/null 2>&1
"$here/docker/ros.sh" python3 /nav/tidy.py /out/nav/$map /out/nav/$name/nav-judge.csv
"$here/docker/ros.sh" python3 /nav/bend.py /out/nav/$name/nav-judge.csv /out/nav/$map /out/nav/$map-
    | bent
```

## `nav/tidy.py`

เก็บจุดเทา (บทที่ 16) · 32 บรรทัด

```python
"""python3 /nav/tidy.py <folder of a map> [survey judge.csv]   fills the grey specks of a map that s
    | lam_toolbox saved: spots thinner than a metre between seen ground that no beam happened to hit
    | .
A tuk-tuk that must not drive over unknown ground is stopped by a single one of them, even in the ga
    | te it came through. With a survey: where the tuk-tuk itself has driven, the ground is free, wh
    | atever the scanner says. On a square without walls within 30 m no beam comes back, and slam_to
    | olbox leaves
the very spot it stands on grey. Keeps the old picture as map_raw.pgm. Needs numpy, no ROS."""
import csv, json, shutil, sys
from pathlib import Path
import numpy as np

f = Path(sys.argv[1]) / 'map.pgm'; raw = f.with_name('map_raw.pgm')
if not raw.exists(): shutil.copy(f, raw)
b = raw.read_bytes(); parts, i = [], 0
while len(parts) < 4:
    j = b.index(b'\n', i); parts += [] if b[i:i + 1] == b'#' else b[i:j].split(); i = j + 1
w, h = int(parts[1]), int(parts[2]); m = np.frombuffer(b, np.uint8, w * h, i).reshape(h, w).copy(); 
    | grey = (m > 50) & (m < 250); K = 5


def every(a, k):
    """True where the k x k square that begins there is all true."""
    s = np.pad(a.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0))); return s[k:, k:] - s[:-k, 
    | k:] - s[k:, :-k] + s[:-k, :-k] == k * k


full = every(grey, K); large = np.zeros((h + K, w + K), np.int32); large[:h - K + 1, :w - K + 1] = f
    | ull   # squares of unknown ground, spread out again to all their cells
c = np.pad(large.cumsum(0).cumsum(1), ((K, 0), (K, 0))); large = (c[K:K + h, K:K + w] - c[:h, K:K + 
    | w] - c[K:K + h, :w] + c[:h, :w]) > 0
speck = grey & ~large; m[speck] = 254; track = np.zeros_like(grey)
if len(sys.argv) > 2:
    y = dict(l.split(':', 1) for l in f.with_name('map.yaml').read_text().splitlines() if ':' in l);
    |  r = float(y['resolution']); ox, oy, _ = json.loads(y['origin']); WIDE = 1.9   # metres to eac
    | h side of the middle of the tuk-tuk
    a = np.array([[float(v) for v in q[4:6]] for q in list(csv.reader(open(sys.argv[2])))[1:]]); n =
    |  int(WIDE / r); keep = [0]
    for i in range(len(a)):
        if np.hypot(*(a[i] - a[keep[-1]])) > .5: keep.append(i)
    for x, z in a[keep]:
        i, j = int((x - ox) / r), h - 1 - int((z - oy) / r); track[max(0, j - n):j + n + 1, max(0, i
    |  - n):i + n + 1] = True
    track &= m > 50; m[track & (m < 250)] = 254
f.write_bytes(b'P5\n%d %d\n255\n' % (w, h) + m.tobytes()); print(f'{speck.sum() * .04:.0f} m2 of spe
    | cks filled, {(track & grey & large).sum() * .04:.0f} m2 under its own wheels, {((m > 50) & (m 
    | < 250)).mean():.0%} of the picture stays unknown')
```

## `ws/src/yipeng_nav/yipeng_nav/ride.py`

ขอเที่ยวขับจาก Nav2 (บทที่ 1, 17) · 58 บรรทัด

```python
"""Asks Nav2 for rides, one after the other, and writes down what came of them. It asks like any pro
    | gram would: action /navigate_to_pose. The numbers come from the true world.
rides: ids of places.json, or x:y:yaw; with +lanes behind it: by the tree trees/lanes.xml, along the
    |  lanes    out: a JSON file
places: where the kerbs lie on its own map (nav/bend.py). What is written down (off, turned) is alwa
    | ys measured in the true town."""
import json, math, sys, time
from pathlib import Path
import rclpy
from ament_index_python.packages import get_package_share_directory
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from std_msgs.msg import Float32, UInt32
from yipeng_city.marks import KEPT, heading, pose
from yipeng_city.town import Town
from yipeng_msgs.msg import VehicleArray

AXLE = .88


class Ride(Node):
    def __init__(self):
        super().__init__('ride'); p = lambda n, d: self.declare_parameter(n, d).value; self.rides, s
    | elf.out, self.limit = p('rides', '').split(','), p('out', '/out/rides.json'), p('limit', 400.)
        self.places = Town().places; own = p('places', ''); self.own = json.loads(Path(own).read_tex
    | t()) if own else {}; self.trees = Path(get_package_share_directory('yipeng_nav')) / 'trees'; s
    | elf.me, self.v, self.way, self.contacts, self.room, self.least, self.back = None, 0., 0., 0, 9
    | 9., 99., 0.; self.client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self.create_subscription(VehicleArray, '/tuktuk/vehicle', self.here, 20); self.create_subscr
    | iption(UInt32, '/tuktuk/contacts', lambda m: setattr(self, 'contacts', m.data), KEPT); self.cr
    | eate_subscription(Float32, '/tuktuk/clearance', self.near, 10)

    def near(self, m): self.least = min(self.least, m.data)
    def here(self, m):
        v = m.vehicles[0]; at = (v.pose.position.x, v.pose.position.y, heading(v.pose.orientation));
    |  d = math.hypot(at[0] - self.me[0], at[1] - self.me[1]) if self.me else 0.
        self.way += d; self.back += d if v.speed < 0 else 0.; self.me = at

    def wait(self, until, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not until(): rclpy.spin_once(self, timeout_sec=.05)
        return until()

    def run(self):
        out = []; ok = self.wait(lambda: self.me, 60) and self.client.wait_for_server(timeout_sec=90
    | .); self.wait(lambda: False, 8)   # the costmaps fill
        if not ok: print('Nav2 did not come up', flush=True); return 1
        for ride in self.rides:
            name, _, tree = ride.partition('+'); x, y, a = self.places[name]['kerb'] if name in self
    | .places else map(float, name.split(':'))
            gx, gy, ga = self.own[name]['kerb'] if name in self.own else (x, y, a); g = NavigateToPo
    | se.Goal(behavior_tree=str(self.trees / f'{tree}.xml') if tree else ''); g.pose.header.frame_id
    |  = 'map'; g.pose.pose = pose(gx - AXLE * math.cos(ga), gy - AXLE * math.sin(ga), ga); t0, w0, 
    | b0, c0, self.least, says = time.monotonic(), self.way, self.back, self.contacts, 99., {}
            f = self.client.send_goal_async(g, feedback_callback=lambda m: says.update(recoveries=m.
    | feedback.number_of_recoveries)); self.wait(f.done, 20); h = f.result() if f.done() else None; 
    | r = None
            if h and h.accepted:
                f = h.get_result_async(); self.wait(f.done, self.limit)
                if f.done(): r = f.result()
                else: h.cancel_goal_async(); self.wait(f.done, 10)
            off = math.hypot(self.me[0] - x, self.me[1] - y); turned = math.degrees(abs(math.remaind
    | er(self.me[2] - a, 2 * math.pi)))
            out.append(dict(ride=ride, arrived=bool(r and r.status == GoalStatus.STATUS_SUCCEEDED), 
    | says=(r.result.error_msg if r else 'refused' if not h or not h.accepted else 'too late'), off=
    | off, turned=turned, metres=self.way - w0, backwards=self.back - b0, seconds=time.monotonic() -
    |  t0, contacts=self.contacts - c0, least_room=self.least, **says))
            print(json.dumps(out[-1]), flush=True)
            with open(self.out, 'w') as file: json.dump(out, file, indent=1)
        return int(not all(o['arrived'] and not o['contacts'] for o in out))


def main():
    rclpy.init(); node = Ride()
    try: code = node.run()
    except KeyboardInterrupt: code = 1
    node.destroy_node(); rclpy.try_shutdown(); sys.exit(code)
```

## `nav/ride.sh`

ขับหนึ่งรอบไม่เปิดจอ (บทที่ 17) · 7 บรรทัด

```bash
#!/bin/bash
# nav/ride.sh <name> <seconds at most> <map: a folder of out/nav or of nav/maps> <rides> [launch arg
    | uments ...]   rides with Nav2 in a container of its own; results in out/nav/<name>/
here=$(cd "$(dirname "$0")/.." && pwd); name=$1; secs=$2; map=$3; rides=$4; shift 4; o=$here/out/nav
    | /$name; mkdir -p "$o"; export IMAGE=yipeng-ros2-nav NAME=yipeng2-$name CPUS=${CPUS:-3}
where=/out/nav/$map; [ -d "$here/nav/maps/$map" ] && where=/nav/maps/$map   # a map that comes with 
    | the code, or one of your own
trap 'docker stop -t 5 $NAME >/dev/null 2>&1' EXIT
timeout -s INT "$secs" "$here/docker/ros.sh" ros2 launch yipeng_nav nav.launch.py view:=false map:=$
    | where/map.yaml keepout:=$where/keepout.yaml rides:=$rides out:=/out/nav/$name/nav stop:=true "
    | $@" > "$o/log.txt" 2>&1
cat "$o/nav-rides.json"; grep -E "WARN|ERROR|FATAL" "$o/log.txt" | sed -E 's/\[[0-9.]+\]//' | cut -c
    | 1-200 | sort | uniq -c | sort -rn | head -${LINES_:-15}
```

## `nav/battery.sh`

สนามสอบ (บทที่ 17) · 12 บรรทัด

```bash
#!/bin/bash
# nav/battery.sh <map folder> <runs at the same time> <seconds each> <name|rides|launch arguments> .
    | ..   many rides, a few at a time; one line each at the end
cd "$(dirname "$0")/.." || exit 1; map=$1; at=$2; secs=$3; shift 3
printf '%s\n' "$@" | xargs -P "$at" -I{} bash -c 'IFS="|" read -r n r a <<< "{}"; nav/ride.sh "$n" '
    | "$secs"' '"$map"' "$r" $a > /dev/null 2>&1'
for x in "$@"; do n=${x%%|*}; python3 - "$n" <<P
import json,sys
n=sys.argv[1]
try: r=json.load(open(f'out/nav/{n}/nav-rides.json')); j=json.load(open(f'out/nav/{n}/nav-judge.json
    | '))
except Exception as e: print(n,'nothing:',e); raise SystemExit
print(n,'| '.join(f"{q['ride']}: {'arrived' if q['arrived'] else 'NOT there'} {q['metres']:.0f} m {q
    | ['seconds']:.0f} s, off {q['off']:.1f} m {q['turned']:.0f} deg, contacts {q['contacts']}, room
    |  {q['least_room']:.2f}, recoveries {q.get('recoveries')}" for q in r),'| lost by rms %.2f most
    |  %.2f m'%(j['believed']['rms'],j['believed']['most']))
P
done
```

## `nav/table.py`

ตารางผลทุกเที่ยว (บทที่ 17) · 14 บรรทัด

```python
"""python3 nav/table.py [maps|rides] [name ...]   the measured runs of the book, out of nav/results/
    | runs.json; the rides themselves lie beside it as <name>.csv, one line every half second:
t, true x y yaw, believed x y yaw, wheels alone x y yaw. No ROS, no numpy."""
import json, sys
from pathlib import Path
runs = json.loads((Path(__file__).parent / 'results/runs.json').read_text()); what = sys.argv[1] if 
    | len(sys.argv) > 1 else 'rides'; names = sys.argv[2:]
if what == 'maps':
    print(f"{'map':<16}{'metres':>7}{'rms':>8}{'worst':>8}{'end':>8}{'wheels alone, end':>20}")
    for n, r in runs['maps'].items():
        if not names or n in names: print(f"{n:<16}{r['way']:7.0f}{r['believed']['rms']:8.1f}{r['bel
    | ieved']['most']:8.1f}{r['believed']['end']:8.1f}{r['wheels']['end']:20.1f}")
else:
    print(f"{'run':<10}{'ride':<18}{'arrived':<9}{'m':>6}{'s':>5}{'off m':>8}{'turned':>8}{'touched'
    | :>9}{'room m':>8}{'recoveries':>12}")
    for n, r in runs['rides'].items():
        if names and n not in names: continue
        for q in r: print(f"{n:<10}{q['ride']:<18}{'yes' if q['arrived'] else 'NO':<9}{q['metres']:6
    | .0f}{q['seconds']:5.0f}{q['off']:8.1f}{q['turned']:8.0f}{q['contacts']:9d}{q['least_room']:8.2
    | f}{q.get('recoveries', 0):12d}")
```

## `ws/src/yipeng_nav/test/test_judge.py`

เทสต์ (บทที่ 4, 14, 15) · 35 บรรทัด

```python
import math
import pytest
from yipeng_nav.judge import sums


def test_the_sums_of_a_ride_one_knows():
    rows = [(t, t, 0, 0, t, 3, math.pi - .01, t + 4, 3, -.1) for t in range(11)]; s = sums(rows)
    assert s['way'] == pytest.approx(10) and s['seconds'] == 10 and s['samples'] == 11
    assert s['believed']['rms'] == pytest.approx(3) and s['wheels']['most'] == pytest.approx(5) and 
    | s['wheels']['turn_rms'] == pytest.approx(math.degrees(.1))


def test_angles_go_the_short_way_round(): assert sums([(0, 0, 0, math.pi - .01, 0, 0, -math.pi + .01
    | , 0, 0, 0)])['believed']['turn_most'] == pytest.approx(math.degrees(.02))
def test_nothing_measured_says_so(): assert sums([]) == dict(samples=0)


def test_a_bend_that_is_only_a_shift_and_a_turn_is_found():
    import sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).resolve().parents[4] / 
    | 'nav'), '/nav']
    from bend import Bend
    a = .1; c, s = math.cos(a), math.sin(a); on = lambda x, y: (5 + c * x - s * y, -3 + s * x + c * 
    | y)
    b = Bend([(t, 2. * t, 0., 0., *on(2. * t, 0.), a, 0, 0, 0) for t in range(50)]); x, y, yaw = b(4
    | 0., 7., .5)
    assert (x, y) == pytest.approx(on(40., 7.), abs=1e-6) and yaw == pytest.approx(.6)


def test_the_lanes_become_a_graph_that_only_goes_with_the_traffic():
    import sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).resolve().parents[4] / 
    | 'nav'), '/nav']
    import lanes; from yipeng_city.town import Town
    nodes, edges = lanes.graph(Town(lanes.src / 'yipeng_city/data'), (480, -260, 960, 420)); assert 
    | len(nodes) > 300
    assert all(0 <= a < len(nodes) and 0 <= b < len(nodes) and math.hypot(nodes[a][0] - nodes[b][0],
    |  nodes[a][1] - nodes[b][1]) < 40 for a, b, _ in edges)


def test_dead_ends_leave_the_graph():
    import sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).resolve().parents[4] / 
    | 'nav'), '/nav']
    import lanes
    nodes, edges = lanes.alive([(i, 0) for i in range(6)], [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 1, 
    | 5), (2, 4, 5), (4, 5, 5)])   # 0 leads in, 1 2 3 go round, 4 5 end nowhere
    assert nodes == [(0, 0), (1, 0), (2, 0), (3, 0)] and [e[:2] for e in edges] == [(0, 1), (1, 2), 
    | (2, 3), (3, 1)]
```

## `ws/src/yipeng_tuktuk/test/test_wheels.py`

เทสต์ของล้อ (บทที่ 3) · 41 บรรทัด

```python
import math
import pytest
from yipeng_tuktuk.body import AXLE, BASE
from yipeng_tuktuk.wheels import Wheels


def ride(w, v=5., steer=0., seconds=20., dt=.02, at=(10., 20., .7)):
    """A true ride on a circle or a straight line, rear axle first; returns where the middle ends.""
    | "
    x, y, a = at; rx, ry = x - AXLE * math.cos(a), y - AXLE * math.sin(a)
    for _ in range(round(seconds / dt)):
        da = v * dt * math.tan(steer) / BASE; rx += v * dt * math.cos(a + da / 2); ry += v * dt * ma
    | th.sin(a + da / 2); a += da
        w.step(rx + AXLE * math.cos(a), ry + AXLE * math.sin(a), a)
    return rx + AXLE * math.cos(a), ry + AXLE * math.sin(a), a


@pytest.mark.parametrize('v,steer', [(5, 0), (5, .3), (2, -.6), (-2, .4)])
def test_without_faults_the_wheels_are_right(v, steer):
    at = (10., 20., .7); w = Wheels(*at, 0, 0, 0, 0); true = ride(w, v, steer, at=at)
    assert (w.x, w.y) == pytest.approx(true[:2], abs=1e-3) and math.remainder(w.yaw - true[2], 2 * m
    | ath.pi) == pytest.approx(0, abs=1e-6)


def test_large_tyres_make_the_way_longer():
    w = Wheels(0, 0, 0, .01, 0, 0, 0); ride(w, at=(0, 0, 0)); assert w.x == pytest.approx(101., abs=
    | 1e-6) and w.y == 0


def test_a_crooked_fork_bends_a_straight_road():
    w = Wheels(0, 0, 0, 0, math.radians(.1), 0, 0); ride(w, at=(0, 0, 0)); assert w.yaw == pytest.ap
    | prox(100 * math.tan(math.radians(.1)) / BASE, rel=1e-3) and w.y > 3


def test_standing_still_and_being_lifted_count_nothing():
    w = Wheels(0, 0, 0); [w.step(0, 0, 0) for _ in range(500)]; w.jump(50, 50, 1); w.step(50, 50, 1)
    | ; assert (w.x, w.y, w.yaw) == (0, 0, 0)


def test_the_same_seed_gives_the_same_ride():
    a, b, c = Wheels(0, 0, 0, seed=3), Wheels(0, 0, 0, seed=3), Wheels(0, 0, 0, seed=4)
    for w in (a, b, c): ride(w, at=(0, 0, 0))
    assert (a.x, a.y) == (b.x, b.y) != (c.x, c.y)


def test_what_the_tape_measure_found_is_taken_off_again():
    w = Wheels(0, 0, 0, .01, math.radians(.1), 0, 0, book_size=.01, book_fork=math.radians(.1)); tru
    | e = ride(w, 5, .1, at=(0, 0, 0)); assert (w.x, w.y) == pytest.approx(true[:2], abs=.12)
```
