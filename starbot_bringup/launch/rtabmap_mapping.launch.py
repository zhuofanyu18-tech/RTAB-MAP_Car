import os
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    
    # Get package directories
    starbot_bringup_dir = get_package_share_directory('starbot_bringup')
    
    # Include urdf2tf to publish static transforms
    urdf2tf = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(starbot_bringup_dir, 'launch', 'urdf2tf.launch.py')
        )
    )

    # RTAB-Map 核心参数
    parameters = [{
        'frame_id': 'base_footprint', # 你的机器人的基座标系
        'subscribe_depth': True,
        'subscribe_scan': True,
        'subscribe_rgb': True,
        'approx_sync': True,          # 允许不同传感器的时间戳近似同步
        'approx_sync_max_interval': 0.2, # 增加最大同步间隔到200ms
        'queue_size': 50,             # 增加队列大小以处理时间差
        'sync_queue_size': 50,         # 增加同步队列大小
        'use_sim_time': use_sim_time,

        # IMU 相关参数
        'use_imu': True,
        'imu_topic': '/imu',
        'tf_wait_time': 2.0,           # 增加TF等待时间
        'imu_frame_id': 'imu_link',
        'imu_approx_sync': True,       # 允许IMU数据的近似同步
        'imu_queue_size': 50,          # 增加IMU队列大小
        'imu_sync_tolerance': 0.2,     # 增加IMU同步容忍度到200ms
        'sync_tolerance': 0.2,          # 增加整体同步容忍度到200ms
        'imu_rate':100.0,             # 设置IMU频率为100Hz，与ESP32的10ms定时器匹配
        'imu_use_topic_rate': True,     # 使用话题的实际频率
        'imu_interpolation': True,      # 启用IMU数据插值
        'imu_filtering': True,          # 启用IMU数据滤波

        # 将地图直接保存到你的功能包源码目录中
        'database_path': os.path.join(starbot_bringup_dir, 'maps', 'rtabmap_3d.db'),
        
        # 3D 到 2D 压缩和地图生成的关键参数
        'Grid/FromDepth': 'true',     # 是否从深度图像生成 2D 栅格地图障碍物
        'Grid/RangeMax': '4.0',       # D435i 的有效深度范围
        'Grid/RayTracing': 'true',    # 开启光线追踪以清理动态障碍物
        'Grid/3D': 'true',            # 内部保存 3D 体素地图
        'Reg/Strategy': '1',          # 1=ICP (使用激光雷达进行位姿图优化对齐)
        'Reg/Force3DoF': 'true',      # 2D lidar only constrains X/Y/Yaw, not Z
        'RGBD/NeighborLinkRefining': 'true',
        
        # 内存管理，设为 false 表示处于 SLAM 建图模式
        'Mem/IncrementalMemory': 'true',
        'Mem/InitWMWithAllNodes': 'false'
    }]

    # 话题重映射 (根据你实际的话题名进行调整)
    remappings = [
        ('rgb/image', '/camera/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/camera/color/camera_info'),
        ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
        ('scan', '/scan'),
        ('odom', '/odom')
    ]

    return LaunchDescription([
        # Launch urdf2tf to publish static transforms
        urdf2tf,
        
        # RTAB-Map SLAM 节点
        Node(
            package='rtabmap_slam',
            executable='rtabmap',
            name='rtabmap',
            parameters=parameters,
            remappings=remappings,
            output='screen',
            arguments=['-d'] # -d 表示启动时删除旧数据库，开始全新建图
        ),

        # 可选：启动 rtabmap_viz 进行实时的 3D 过程可视化
        Node(
            package='rtabmap_viz',
            executable='rtabmap_viz',
            name='rtabmap_viz',
            parameters=parameters,
            remappings=remappings,
            output='screen'
        ),

        # 3. 启动常规的 RViz2 (查看生成的 2D /map 投影)
        # 这里复用了你工作空间中的 nav2_default_view.rviz
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2_mapping',
            arguments=['-d', PathJoinSubstitution([
                FindPackageShare('starbot_nav2'),
                'config',
                'nav2_default_view.rviz'
            ])],
            output='screen'
        )
    ])