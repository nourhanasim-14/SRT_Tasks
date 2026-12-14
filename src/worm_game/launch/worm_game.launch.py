import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    params = os.path.join(
        get_package_share_directory('worm_game'), 'config', 'params.yaml')

    return LaunchDescription([
        Node(
            package='turtlesim',
            executable='turtlesim_node',
            name='turtlesim',
            output='screen'),
        Node(
            package='worm_game',
            executable='game_manager',
            name='game_manager',
            parameters=[params],
            output='screen'),
        Node(
            package='worm_game',
            executable='hunt_server',
            name='hunt_server',
            parameters=[params],
            output='screen'),
        Node(
            package='worm_game',
            executable='hunt_client',
            name='hunt_client',
            parameters=[params],
            output='screen'),
    ])