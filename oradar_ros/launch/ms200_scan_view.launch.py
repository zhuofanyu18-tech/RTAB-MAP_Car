#!/usr/bin/env python3
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource

def generate_launch_description():
    # RViZ2 settings
    rviz2_config = os.path.join(
        get_package_share_directory('oradar_lidar'),
        'rviz2',
        'oradar_scan.rviz'
    )
    
    # 修复：使用正确的参数名
    rviz2_node = Node(
        package='rviz2',
        executable='rviz2',           # 改为 executable
        name='rviz2_show',            # 改为 name
        arguments=['-d', rviz2_config],
        output='screen'
    )

    # Include OrdLidar launch file
    ordlidar_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(
                get_package_share_directory('oradar_lidar'),
                'launch/ms200_scan.launch.py'
            )
        ])
    )

    # 直接返回 LaunchDescription
    return LaunchDescription([
        ordlidar_launch,
        rviz2_node
    ])