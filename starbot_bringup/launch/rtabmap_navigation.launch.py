import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')

    parameters = [{
        'frame_id': 'base_footprint',
        'subscribe_depth': True,
        'subscribe_scan': True,
        'approx_sync': True,
        'use_sim_time': use_sim_time,
        
        # IMU 相关参数
        'use_imu': True,
        'imu_topic': '/imu',
        'tf_wait_time': 0.5,
        
        # 功能包源码目录中读取地图
        'database_path': os.path.join(get_package_share_directory('starbot_bringup'), 'maps', 'rtabmap_3d.db'),

        'Grid/FromDepth': 'true',
        'Grid/3D': 'true',
        
        # # 加载刚才建好的同一个数据库
        # 'database_path': '~/.ros/rtabmap_3d.db', 
        
        # 核心区别：切换为纯定位模式
        'Mem/IncrementalMemory': 'false', 
        'Mem/InitWMWithAllNodes': 'true'  
    }]

    remappings = [
        ('rgb/image', '/camera/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/camera/color/camera_info'),
        ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
        ('scan', '/scan'),
        ('odom', '/odom')
    ]

    # 获取你自己的 Nav2 参数文件路径
    nav2_params_file = PathJoinSubstitution([
        FindPackageShare('starbot_nav2'), 'config', 'yuan.yaml'
    ])

    return LaunchDescription([
        # 1. RTAB-Map 定位节点 (代替 AMCL 和 map_server)
        Node(
            package='rtabmap_slam',
            executable='rtabmap',
            name='rtabmap',
            parameters=parameters,
            remappings=remappings,
            output='screen'
        ),

        # 2. 启动 Nav2 (关闭默认的 amcl 和 map_server)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                PathJoinSubstitution([
                    FindPackageShare('nav2_bringup'), 'launch', 'navigation_launch.py'
                ])
            ),
            launch_arguments={
                'use_sim_time': use_sim_time,
                'params_file': nav2_params_file,
                'amcl': 'False',        # 禁用 Nav2 的 AMCL
                'map_subscribe': 'True' # 让 Nav2 代价地图直接订阅 /map 话题
            }.items()
        ),

        # 3. 启动 RViz2 进行导航交互
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2_navigation',
            arguments=['-d', PathJoinSubstitution([
                FindPackageShare('starbot_nav2'), 'config', 'nav2_default_view.rviz'
            ])],
            output='screen'
        )
    ])