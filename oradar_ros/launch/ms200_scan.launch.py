#!/usr/bin/env python3
from launch import LaunchDescription
from launch_ros.actions import Node

"""
   | 参数名      | 数据类型 | 描述                                                         |
   | ----------- | -------- | ------------------------------------------------------------ |
   | frame_id    | string   | 激光雷达坐标系名称。 默认为laser_frame                       |
   | scan_topic  | string   | LaserScan主题名。 默认为scan                                 |
   | port_name   | string   | 激光雷达串口名称。 默认值为/dev/ttyACM0                      |
   | baudrate    | int      | 雷达串口波特率.。 默认值为230400                             |
   | angle_min   | double   | 最小角度，单位度，取值范围[0, 360]。 默认值为0 |
   | angle_max   | double   | 最大角度，单位度，取值范围[0, 360]。 默认值为360 |
   | range_min   | double   | 最小距离，单位米，默认值为0.05                               |
   | range_max   | double   | 最大距离，单位米，默认值为20.0                               |
   | clockwise    | bool     | 配置点云方向，true为顺时针， false为逆时针。默认为false |
   | motor_speed | int      | 雷达转速，单位Hz，取值范围为5~15Hz。默认值为10Hz             |
"""

def generate_launch_description():
    # OrdLidar MS200 Node
    ordlidar_node = Node(
        package='oradar_lidar',
        executable='oradar_scan',   
        name='MS200',        
        output='screen',
        parameters=[
            {'device_model': 'MS200'},
            {'frame_id': 'lidar'},
            {'scan_topic': '/lidar/scan'},
            {'port_name': '/dev/oradar'},
            {'baudrate': 230400},
            {'angle_min': 0.0},
            {'angle_max': 360.0},
            {'range_min': 0.05},
            {'range_max': 20.0},
            {'clockwise': False},
            {'motor_speed': 10}
        ]
    )


    # lidar_link to laser_frame tf node
    laser_link_to_laser_tf_node = Node(
        package='tf2_ros',
        executable='static_transform_publisher', 
        name='lidar_link_to_base_laser',     
        arguments=['0', '0', '0.05', '0', '0', '0', 'laser_link', 'lidar']
    )

    return LaunchDescription([
        ordlidar_node,
        laser_link_to_laser_tf_node
    ])
