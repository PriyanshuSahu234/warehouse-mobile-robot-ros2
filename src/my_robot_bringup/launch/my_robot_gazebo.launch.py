import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch.substitutions import Command
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():

    # ── Paths ──────────────────────────────────────────────────────────────
    urdf_path = os.path.join(
        get_package_share_directory('my_robot_description'),
        'urdf', 'my_robot.urdf.xacro'
    )

    gazebo_config_path = os.path.join(
        get_package_share_directory('my_robot_bringup'),
        'config', 'gazebo_bridge.yaml'
    )

    world_path = os.path.join(
        get_package_share_directory('my_robot_bringup'),
        'worlds', 'test_world.sdf'
    )

    gz_sim_share = get_package_share_directory('ros_gz_sim')

    # ── robot_state_publisher ──────────────────────────────────────────────
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': ParameterValue(
                Command(['xacro ', urdf_path]),
                value_type=str
            ),
            'use_sim_time': True,
        }]
    )

    # ── Gazebo sim ─────────────────────────────────────────────────────────
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_sim_share, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': f'{world_path} -r'}.items()
    )

    # ── Spawn robot ────────────────────────────────────────────────────────
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-x', '1.0',
            '-y', '0.0',
            '-z', '0.1',
            '-R', '0',
            '-P', '0',
            '-Y', '0',
        ]
    )

    # ── Bridge for everything EXCEPT /scan ────────────────────────────────
    # /scan is handled separately below with BEST_EFFORT QoS
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='ros_gz_bridge',
        parameters=[{
            'config_file': gazebo_config_path,
        }]
    )

    # ── Dedicated /scan bridge with BEST_EFFORT QoS ───────────────────────
    # ros_gz_bridge 0.244.x ignores publisher_qos in yaml,
    # so we override it here via node parameters instead.
    scan_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='scan_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[ignition.msgs.LaserScan'
        ],
        parameters=[{
            'qos_overrides./scan.publisher.reliability': 'best_effort',
            'qos_overrides./scan.publisher.history':     'keep_last',
            'qos_overrides./scan.publisher.depth':       5,
        }]
    )

    return LaunchDescription([
        robot_state_publisher,
        gz_sim,
        spawn_robot,
        bridge,
        scan_bridge,
    ])
