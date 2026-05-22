#!/usr/bin/env python3
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os
import math

def generate_launch_description():
    # # 1. 启动雷达（修正配置）
    # lidar_node = Node(
    #     package='oradar_lidar',
    #     executable='oradar_scan',
    #     name='ms200_lidar',
    #     output='screen',
    #     parameters=[{
    #         'device_model': 'MS200',
    #         'frame_id': 'laser_link',
    #         'scan_topic': '/scan',
    #         'port_name': '/dev/oradar',
    #         'baudrate': 230400,
    #         'angle_min': 0.0,           # 弧度制
    #         'angle_max': 2 * math.pi,   # 2π弧度
    #         'range_min': 0.05,
    #         'range_max': 20.0,
    #         'clockwise': False,
    #         'motor_speed': 7           # 降低到7Hz
    #     }]
    # )
    
    # # 2. TF静态变换
    # base_to_laser_tf = Node(
    #     package='tf2_ros',
    #     executable='static_transform_publisher',
    #     name='base_to_laser_tf',
    #     arguments=['0', '0', '0.05', '0', '0', '0', 'base_footprint', 'laser_link']
    # )
    
    # 3. SLAM工具箱（使用自定义配置）
    #slam_config = os.path.expanduser('/home/yu/starbot_ws/src/starbot_bringup/config/slam_diagnostic.yaml')
    # slam_config = os.path.expanduser('/home/luo/star_bot/src/starbot_bringup/config/mapper_params_online_async.yaml')
    starbot_bringup_dir = get_package_share_directory('starbot_bringup')
    slam_config = os.path.join(starbot_bringup_dir, 'config', 'mapper_params_online_async.yaml')
    
    
    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[slam_config, {'use_sim_time': False}],
        remappings=[
            ('/scan', '/scan'),
            ('/map', '/map'),
            ('/map_metadata', '/map_metadata')
        ],
        # 设置日志级别，减少输出
        ros_arguments=['--log-level', 'slam_toolbox:=WARN']
    )
    
    # # 4. 地图服务器（可选）
    # map_saver = Node(
    #     package='nav2_map_server',
    #     executable='map_saver_cli',
    #     name='map_saver',
    #     output='screen',
    #     arguments=['-f', '~/map', '--ros-args', '-p', 'save_map_timeout:=10000'],
    #     condition=launch.conditions.IfCondition(False)  # 默认不启动
    # )
    
    return LaunchDescription([
        # lidar_node,
        # base_to_laser_tf,
        slam_node,
        # map_saver  # 需要时启用
    ])