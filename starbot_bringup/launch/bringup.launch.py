from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os

"""
    1. 对于雷达的启动配置
    2. urdf2tf的启动
    3. microros agent的启动
    4. EKF融合odom+IMU，发布/odom及odom->base_footprint TF（替代odom2tf）
"""
def generate_launch_description():
    starbot_bringup_dir = get_package_share_directory('starbot_bringup')
    lidar_dir = get_package_share_directory('oradar_lidar')
    time_fix_pkg_dir = get_package_share_directory('time_fix_pkg')
    ekf_dir = get_package_share_directory('ekf_odom_fusion')
    imu_dir = get_package_share_directory('wit_ros2_imu') 

    urdf2tf = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(starbot_bringup_dir, 'launch', 'urdf2tf.launch.py')
        )
    )

    scan_process = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(time_fix_pkg_dir, 'launch', 'scan_process.launch.py')
        )
    )

    imu_publisher = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(imu_dir, 'launch', 'imu.launch.py')
        )
    )

    # odom2tf 已由 ekf_odom_fusion 替代（EKF节点内置publish_tf=true）
    # odom2tf = Node(
    #     package='starbot_bringup',
    #     executable='odom2tf',
    #     output='screen'
    # )

    ekf_fusion = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ekf_dir, 'launch', 'ekf_fusion.launch.py')
        )
    )

    microros_agent = Node(
        package='micro_ros_agent',
        executable='micro_ros_agent',
        arguments=['serial', '--dev', '/dev/ttyACM1', '-b', '115200'],
        output='screen'
    )

    ms200_scan = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(lidar_dir, 'launch', 'ms200_scan.launch.py')
        )
    )

    return LaunchDescription([
        urdf2tf,
        ekf_fusion,
        imu_publisher,
        scan_process,
        microros_agent,
        ms200_scan,
    ])