"""The town without a window, and the proof: ros2 launch yipeng_bringup prove.launch.py seed:=1 out:=/out/prove-1.json"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, Shutdown
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('seed', default_value='1'), DeclareLaunchArgument('out', default_value='/out/prove.json'), DeclareLaunchArgument('rides', default_value='thaphae,somphet'),
        IncludeLaunchDescription(PathJoinSubstitution([FindPackageShare('yipeng_bringup'), 'launch', 'town.launch.py']), launch_arguments=dict(view='false', seed=LaunchConfiguration('seed')).items()),
        Node(package='yipeng_bringup', executable='prove', output='screen', on_exit=Shutdown(), parameters=[dict(out=ParameterValue(LaunchConfiguration('out'), value_type=str), rides=ParameterValue(LaunchConfiguration('rides'), value_type=str))]),
    ])
