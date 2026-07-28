import os
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg = get_package_share_directory('my_robot_cartographer')
    config_dir = os.path.join(pkg, 'config')

    return LaunchDescription([
        # Cartographer SLAM node
        Node(
            package='cartographer_ros',
            executable='cartographer_node',
            name='cartographer_node',
            output='screen',
            parameters=[{'use_sim_time': True}],
            arguments=[
                '-configuration_directory', config_dir,
                '-configuration_basename', 'cartographer.lua'
            ],
            remappings=[
                ('scan', '/scan'),   # bridged from Gazebo gz topic /scan
                ('odom', '/odom'),   # bridged from /model/my_robot/odometry
                ('imu', '/imu'),     # bridged from Gazebo /imu
            ]
        ),

        # Publishes /map as OccupancyGrid (needed for RViz and map_saver)
        Node(
            package='cartographer_ros',
            executable='cartographer_occupancy_grid_node',
            name='cartographer_occupancy_grid_node',
            output='screen',
            parameters=[
                {'use_sim_time': True},
                {'resolution': 0.05},
            ]
        ),
        
    ])