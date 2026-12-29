"""The whole town: ros2 launch yipeng_bringup town.launch.py
view:=true          the bridge for the viewer (port 8765 of the container)
vehicles:=90        how many drive in the streets           seed:=1   which ones, and where they start
tour:=a,b,c         places the tuk-tuk drives to by itself, one after the other, round and round (demo); empty: it waits to be asked
start:="[x, y, yaw]" where the tuk-tuk stands at first       lidar:=true         the LiDAR on the roof
drone:=scan         what the drone does at first: scan, follow, home
knows:=true         the tuk-tuk knows its true place; false: crooked wheels, and somebody else has to find out (yipeng_nav)
guide:=false        without the guide, when somebody else drives (Nav2): both would answer a click on the ground
book_size:= book_fork:=   what a tape measure says about the wheels (share, degrees), see nav/calibrate.py
web:=false          the bridge to the web game (first web/start-web.sh)"""
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

# What the viewer may do: read everything, and write only what one can click there.
MAY = ['^/cmd_vel$', '^/drone/go$', '^/guide/go$', '^/goal_pose$', '^/initialpose$', '^/clicked_point$', '^/move_base_simple/goal$']


def generate_launch_description():
    args = dict(view='true', vehicles='90', seed='1', tour='', start='[806.0, -60.5, 3.1416]', web='false', lidar='true', drone='scan', web_url='ws://host.docker.internal:8862', room='', knows='true', wheel_seed='1', book_size='0.0', book_fork='0.0', guide='true')
    v = {k: LaunchConfiguration(k) for k in args}; num = lambda k: ParameterValue(v[k], value_type=int)
    urdf = (Path(get_package_share_directory('yipeng_tuktuk')) / 'urdf/tuktuk.urdf').read_text()
    return LaunchDescription([
        *(DeclareLaunchArgument(k, default_value=d) for k, d in args.items()),
        Node(package='yipeng_city', executable='city_node', output='screen'),
        Node(package='yipeng_traffic', executable='traffic_node', output='screen', parameters=[dict(vehicles=num('vehicles'), seed=num('seed'))]),
        Node(package='yipeng_tuktuk', executable='tuktuk_node', output='screen', parameters=[dict(start=ParameterValue(v['start'], value_type=list[float]), knows=ParameterValue(v['knows'], value_type=bool), wheel_seed=num('wheel_seed'), book_size=ParameterValue(v['book_size'], value_type=float), book_fork=ParameterValue(v['book_fork'], value_type=float))]),
        Node(package='yipeng_tuktuk', executable='lidar_node', output='screen', condition=IfCondition(v['lidar'])),
        Node(package='yipeng_drone', executable='drone_node', output='screen', parameters=[dict(mode=ParameterValue(v['drone'], value_type=str))]),
        Node(package='robot_state_publisher', executable='robot_state_publisher', output='log', parameters=[dict(robot_description=urdf, publish_frequency=25.)]),
        Node(package='yipeng_guide', executable='guide_node', output='screen', condition=IfCondition(v['guide']), parameters=[dict(tour=ParameterValue(v['tour'], value_type=str))]),
        Node(package='yipeng_stations', executable='stations_node', output='screen'),
        Node(package='yipeng_bridge', executable='bridge_node', output='screen', condition=IfCondition(v['web']), parameters=[dict(room=ParameterValue(v['room'], value_type=str), url=ParameterValue(v['web_url'], value_type=str))]),
        # 0.0.0.0 is the container; docker opens the port on the loopback of the host only, tailscale serve does the rest.
        Node(package='foxglove_bridge', executable='foxglove_bridge', output='log', condition=IfCondition(v['view']),
             parameters=[dict(port=8765, address='0.0.0.0', num_threads=2, max_qos_depth=5, sysinfo=False, client_topic_whitelist=MAY, param_whitelist=['(?!)'], service_whitelist=['(?!)'], capabilities=['clientPublish', 'connectionGraph', 'assets'])]),
    ])
