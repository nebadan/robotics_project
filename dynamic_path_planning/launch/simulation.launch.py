#!/usr/bin/env python3
"""Main simulation launch file for dynamic path planning project."""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, ExecuteProcess
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, Command
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    # Package directories
    pkg_share = get_package_share_directory('dynamic_path_planning')
    ros_gz_sim_share = get_package_share_directory('ros_gz_sim')

    # Paths
    urdf_path = os.path.join(pkg_share, 'description', 'robot.urdf.xacro')
    world_path = os.path.join(pkg_share, 'worlds', 'dynamic_obstacles.sdf')
    rviz_config_path = os.path.join(pkg_share, 'config', 'rviz_config.rviz')

    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz = LaunchConfiguration('rviz')
    x_pose = LaunchConfiguration('x_pose')
    y_pose = LaunchConfiguration('y_pose')
    yaw = LaunchConfiguration('yaw')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock'
    )

    declare_rviz = DeclareLaunchArgument(
        'rviz',
        default_value='true',
        description='Launch RViz'
    )

    declare_x_pose = DeclareLaunchArgument(
        'x_pose',
        default_value='-6.0',
        description='Initial X position of the robot'
    )

    declare_y_pose = DeclareLaunchArgument(
        'y_pose',
        default_value='6.0',
        description='Initial Y position of the robot'
    )

    declare_yaw = DeclareLaunchArgument(
        'yaw',
        default_value='0.0',
        description='Initial yaw angle of the robot'
    )

    # Process the URDF file using xacro
    robot_description_content = Command(['xacro ', urdf_path])
    robot_description = {'robot_description': robot_description_content}

    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[robot_description, {'use_sim_time': use_sim_time}]
    )

    # Start Gazebo Harmonic with the world
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_share, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': ['-r -v4 ', world_path],
            'on_exit_shutdown': 'true'
        }.items()
    )

    # Spawn the robot in Gazebo
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'diff_drive_robot',
            '-topic', 'robot_description',
            '-x', x_pose,
            '-y', y_pose,
            '-z', '0.1',
            '-Y', yaw
        ],
        output='screen'
    )

    # Bridge - connect Gazebo topics to ROS2
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            # Command velocity (ROS2 -> Gazebo)
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            # Clock
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            # Odometry from diff_drive plugin
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
            # Ground truth pose from Pose Publisher plugin
            '/model/diff_drive_robot/pose@geometry_msgs/msg/Pose[gz.msgs.Pose',
            # Lidar scan
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            # Camera image
            '/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image',
            # Camera info
            '/camera/camera_info@sensor_msgs/msg/CameraInfo[gz.msgs.CameraInfo',
            # Joint states
            '/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model',
        ],
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # Odom to TF node - converts odometry messages to TF transforms
    odom_to_tf = Node(
        package='dynamic_path_planning',
        executable='odom_to_tf.py',
        name='odom_to_tf',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # Static transform publisher for map -> odom
    # This provides the map frame for RViz visualization.
    # Robot spawns at (-6, 6) in Gazebo, odom starts at (0, 0) relative to spawn.
    # AMCL tf_broadcast is disabled to avoid conflicts.
    static_tf_map_odom = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_map_odom',
        arguments=['-6', '6', '0', '0', '0', '0', 'map', 'odom'],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # RViz
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_path],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz),
        output='screen'
    )

    return LaunchDescription([
        declare_use_sim_time,
        declare_rviz,
        declare_x_pose,
        declare_y_pose,
        declare_yaw,
        gz_sim,
        robot_state_publisher,
        spawn_robot,
        bridge,
        odom_to_tf,
        static_tf_map_odom,
        rviz,
    ])
