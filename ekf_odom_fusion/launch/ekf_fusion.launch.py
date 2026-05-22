from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('odom_frame',  default_value='odom'),
        DeclareLaunchArgument('base_frame',  default_value='base_footprint'),
        DeclareLaunchArgument('publish_tf',  default_value='true'),

        # 过程噪声 Q
        DeclareLaunchArgument('q_x',    default_value='0.01'),
        DeclareLaunchArgument('q_y',    default_value='0.01'),
        DeclareLaunchArgument('q_yaw',  default_value='0.005'),
        DeclareLaunchArgument('q_vx',   default_value='0.05'),
        DeclareLaunchArgument('q_vy',   default_value='0.05'),
        DeclareLaunchArgument('q_vyaw', default_value='0.02'),

        # 轮式里程计观测噪声 R_odom（不信任轮式里程计）
        DeclareLaunchArgument('r_x',   default_value='0.2'),
        DeclareLaunchArgument('r_y',   default_value='0.2'),
        DeclareLaunchArgument('r_yaw', default_value='0.5'),
        DeclareLaunchArgument('r_vx',  default_value='0.2'),
        DeclareLaunchArgument('r_vy',  default_value='0.2'),

        # IMU 姿态角观测噪声（极信任 IMU）
        DeclareLaunchArgument('r_imu_yaw', default_value='0.001'),

        Node(
            package='ekf_odom_fusion',
            executable='ekf_node',
            name='ekf_odom_fusion',
            output='screen',
            parameters=[{
                'odom_frame':  LaunchConfiguration('odom_frame'),
                'base_frame':  LaunchConfiguration('base_frame'),
                'publish_tf':  LaunchConfiguration('publish_tf'),
                'q_x':         LaunchConfiguration('q_x'),
                'q_y':         LaunchConfiguration('q_y'),
                'q_yaw':       LaunchConfiguration('q_yaw'),
                'q_vx':        LaunchConfiguration('q_vx'),
                'q_vy':        LaunchConfiguration('q_vy'),
                'q_vyaw':      LaunchConfiguration('q_vyaw'),
                'r_x':         LaunchConfiguration('r_x'),
                'r_y':         LaunchConfiguration('r_y'),
                'r_yaw':       LaunchConfiguration('r_yaw'),
                'r_vx':        LaunchConfiguration('r_vx'),
                'r_vy':        LaunchConfiguration('r_vy'),
                'r_imu_yaw':   LaunchConfiguration('r_imu_yaw'),
            }],
        ),
    ])