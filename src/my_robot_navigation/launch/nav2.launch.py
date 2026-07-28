from launch import LaunchDescription
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.actions import Node
from launch.substitutions import Command
from launch.actions import ExecuteProcess, TimerAction, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
import os
from ament_index_python.packages import get_package_share_path, get_package_share_directory


def generate_launch_description():

    # ========== PATHS ==========
    urdf_path = os.path.join(
        get_package_share_path('my_robot_description'),   # was: robot_structure
        'urdf', 'my_robot.urdf.xacro'
    )
    rviz_config_path = os.path.join(
        get_package_share_directory('nav2_bringup'),
        'rviz', 'nav2_default_view.rviz'
    )
    bridge_config = os.path.join(
        get_package_share_path('my_robot_bringup'),       # was: robot_launch
        'config', 'gazebo_bridge.yaml'                    # was: bridge.yaml
    )
    world_path = os.path.join(
        get_package_share_path('my_robot_bringup'),       # was: robot_launch
        'worlds', 'test_world.sdf'                        # was: new_world.sdf
    )
    map_path = os.path.join(
        get_package_share_path('my_robot_navigation'),    # was: hardcoded /home/mansi/...
        'maps', 'my_map.yaml'                             # use carto_map.yaml if preferred
    )
    # nav2_params_path = os.path.join(
    #     get_package_share_path('my_robot_navigation'),    # was: robot_launch
    #     'config', 'nav2_params.yaml'                      # was: nav2_params_default.yaml
    # )
    # nav2_params_path = os.path.join(
    #     get_package_share_path('my_robot_navigation'),    # was: robot_launch
    #     'config', 'nav2_my_params.yaml'                      # was: nav2_params_my.yaml
    # )
    nav2_params_path = os.path.join(
        get_package_share_path('my_robot_navigation'),    # was: robot_launch
        'config', 'nav2_changes_params.yaml'                      # was: nav2_params_changes.yaml
    )

    # ========== ROBOT DESCRIPTION ==========
    robot_description = ParameterValue(
        Command(['xacro ', urdf_path]),
        value_type=str
    )

    # ========== NODES ==========

    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True,
            'publish_frequency': 30.0
        }]
    )

    gazebo = ExecuteProcess(
        cmd=['ign', 'gazebo', world_path, '-r'],
        output='screen'
    )

    delayed_spawn = TimerAction(
        period=5.0,
        actions=[Node(
            package='ros_gz_sim',
            executable='create',
            arguments=[
                '-topic', 'robot_description',
                '-name', 'my_robot',
                '-x', '1.0', '-y', '0.0',
                '-z', '0.1', '-Y', '0.0'
            ],
            output='screen'
        )]
    )

    bridge_node = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['--ros-args', '-p', f'config_file:={bridge_config}'],
        parameters=[{'use_sim_time': True}],
        output='screen'
    )

    # ── Joint State Publisher (delayed to wait for bridge) ──
    delayed_joint_state_publisher = TimerAction(
        period=6.0,
        actions=[Node(
            package='joint_state_publisher',
            executable='joint_state_publisher',
            parameters=[{
                'use_sim_time': True,
                'source_list': ['/joint_states'],
                'rate': 30.0
            }]
        )]
    )

    # ── Static Transforms ──
    lidar_static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='lidar_static_tf',
        arguments=['0', '0', '0.21', '0', '0', '0', 'base_link', 'lidar_link']
    )
    imu_static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='imu_static_tf',
        arguments=['0', '0', '0.2', '0', '0', '0', 'base_link', 'imu_link']
    )
    camera_static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='camera_static_tf',
        arguments=['0.305', '0', '0.1', '0', '0', '0', 'base_link', 'camera_link']
    )

    # ── Nav2 Bringup (delayed 5s) ──
    nav2_bringup = TimerAction(
        period=5.0,
        actions=[IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(
                    get_package_share_directory('nav2_bringup'),
                    'launch', 'bringup_launch.py'
                )
            ),
            launch_arguments={
                'use_sim_time': 'true',
                'map': map_path,
                'params_file': nav2_params_path,
                'autostart': 'true',
            }.items()
        )]
    )

    # ── RViz (delayed 2s) ──
    rviz2_node = TimerAction(
        period=2.0,
        actions=[Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_config_path],
            parameters=[{'use_sim_time': True}]
        )]
    )

    return LaunchDescription([
        robot_state_publisher_node,
        gazebo,
        delayed_spawn,
        bridge_node,
        delayed_joint_state_publisher,
        lidar_static_tf,
        imu_static_tf,
        camera_static_tf,
        nav2_bringup,
        rviz2_node,
    ])