import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    pkg_name = 'time_fix_pkg'
    
    # 配置文件路径
    config_file = os.path.join(
        get_package_share_directory(pkg_name),
        'config',
        'params.yaml'
    )

    return LaunchDescription([
        Node(
            package=pkg_name,
            executable='imu_time_fix', 
            name='imu_time_fix_node',
            output='screen',
            parameters=[config_file],
        )
    ])
