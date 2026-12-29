"""The tuk-tuk finds its way with Nav2 on a map it drew itself: ros2 launch yipeng_nav nav.launch.py map:=/out/nav/loop-ours/map.yaml
keepout:=<mask>.yaml   where it must not go though the scanner sees nothing there (the moat); none: no such mask
graph:=<lanes>.geojson the lanes of the town (nav/lanes.py); then `rides:=somphet+lanes` drives where the traffic drives
tour:=somphet,...      a survey: the guide drives, with the true place; Nav2 only says where it believes to be (nav/bend.py)
places:=<places>.json  kerbs on this very map (nav/bend.py) instead of the true ones
vehicles:=0            or 90                    rides:=thaphae,somphet   goals, one after the other; none: it waits for a click on the ground (/goal_pose)
config:=               another nav.yaml         out:=/out/nav/nav        files of the judge and of the rides"""
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

ARGS = dict(map='', keepout='none', vehicles='0', rides='', out='/out/nav/nav', view='true', seed='1', wheel_seed='2', book_size='0.0', book_fork='0.0', start='[806.0, -60.5, 3.1416]', config='', tree='', graph='', lidar='true', tour='', places='', stop='false')


def nodes(context):
    a = {k: context.launch_configurations[k] for k in ARGS}; share = Path(get_package_share_directory('yipeng_nav')); config = a['config'] or str(share / 'config/nav.yaml'); tree = a['tree'] or str(share / 'trees/tuktuk.xml')
    x, y, yaw = eval(a['start'], {}); import math; r = .88   # where the rear axle stands when the middle stands at x, y
    n = lambda package, name, extra={}, exe=None, **k: Node(package=package, executable=exe or name, name=name, output='screen', parameters=[config, extra], **k)
    managed = ['map_server', 'amcl', 'planner_server', 'controller_server', 'behavior_server', 'bt_navigator']
    town = IncludeLaunchDescription(PythonLaunchDescriptionSource(str(Path(get_package_share_directory('yipeng_bringup')) / 'launch/town.launch.py')),
                                    launch_arguments=dict(knows='false', lidar=a['lidar'], drone='home', tour=a['tour'], guide='true' if a['tour'] else 'false', **{k: a[k] for k in ('vehicles', 'view', 'seed', 'wheel_seed', 'book_size', 'book_fork', 'start')}).items())
    out = [town, n('nav2_map_server', 'map_server', dict(yaml_filename=a['map'])),
           n('nav2_amcl', 'amcl', {'initial_pose.x': x - r * math.cos(yaw), 'initial_pose.y': y - r * math.sin(yaw), 'initial_pose.yaw': yaw}),
           n('nav2_planner', 'planner_server'), n('nav2_controller', 'controller_server'), n('nav2_behaviors', 'behavior_server'), n('nav2_bt_navigator', 'bt_navigator', dict(default_nav_to_pose_bt_xml=tree))]
    if a['graph']: out += [n('nav2_route', 'route_server', dict(graph_filepath=a['graph']))]; managed[-1:-1] = ['route_server']
    if a['keepout'] != 'none':
        out += [n('nav2_map_server', 'keepout_mask_server', dict(yaml_filename=a['keepout']), 'map_server'), n('nav2_map_server', 'keepout_info_server', exe='costmap_filter_info_server')]; managed = ['map_server', 'keepout_mask_server', 'keepout_info_server', *managed[1:]]
    out += [Node(package='nav2_lifecycle_manager', executable='lifecycle_manager', name='lifecycle_manager', output='screen', parameters=[dict(autostart=True, node_names=managed, bond_timeout=20., service_timeout=40.)]),
            Node(package='yipeng_nav', executable='judge', output='screen', parameters=[dict(out=a['out'] + '-judge')])]
    if a['rides'] not in ('', 'none'): out.append(Node(package='yipeng_nav', executable='ride', output='screen', parameters=[dict(rides=a['rides'], places=a['places'], out=a['out'] + '-rides.json')], on_exit=Shutdown() if a['stop'] == 'true' else None))
    return out


def generate_launch_description(): return LaunchDescription([*(DeclareLaunchArgument(k, default_value=d) for k, d in ARGS.items()), OpaqueFunction(function=nodes)])
