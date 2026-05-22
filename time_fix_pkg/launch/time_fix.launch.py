# launch/time_fix.launch.py
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='time_fix_pkg',
            executable='time_fix_node',
            name='time_fix_node',
            output='screen',
            parameters=[
                {'input_topic': '/lidar/scan'},
                {'output_topic': '/scan'},
                {'log_offset': True}
            ],
            remappings=[
                ('/lidar/scan', '/lidar/scan'),  # 原始话题
                ('/scan', '/scan')               # 修正后话题
            ]
        ),
    ])