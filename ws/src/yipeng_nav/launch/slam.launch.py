"""The tuk-tuk draws its own map: ros2 launch yipeng_nav slam.launch.py
The wheels are crooked, nobody tells it where it is. The guide still drives, with the true place, as a driver who knows the town; slam_toolbox gets the scanner and the wheels, nothing else.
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
    args = dict(tour='', vehicles='0', out='/out/slam', slam='true', view='true', seed='1', wheel_seed='1', book_size='0.0', book_fork='0.0', start=start, config=PathJoinSubstitution([FindPackageShare('yipeng_nav'), 'config', 'slam.yaml']))
    v = {k: LaunchConfiguration(k) for k in args}
    return LaunchDescription([
        *(DeclareLaunchArgument(k, default_value=d) for k, d in args.items()),
        IncludeLaunchDescription(PathJoinSubstitution([FindPackageShare('yipeng_bringup'), 'launch', 'town.launch.py']),
                                 launch_arguments=dict(knows='false', lidar='false', drone='home', **{k: v[k] for k in ('tour', 'vehicles', 'view', 'seed', 'wheel_seed', 'book_size', 'book_fork', 'start')}).items()),
        IncludeLaunchDescription(PathJoinSubstitution([FindPackageShare('slam_toolbox'), 'launch', 'online_async_launch.py']), condition=IfCondition(v['slam']),
                                 launch_arguments=dict(slam_params_file=v['config'], use_sim_time='false').items()),
        Node(package='yipeng_nav', executable='judge', output='screen', parameters=[dict(out=ParameterValue(v['out'], value_type=str))]),
    ])
