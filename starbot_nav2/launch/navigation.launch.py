import os
import launch_ros
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    # 获取包路径
    pkg_starbot_nav2 = get_package_share_directory('starbot_nav2')
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')

    # 1. 定义配置参数
    # 默认地图路径（你需要把建好的地图放到 maps 文件夹，或者启动时指定）
    map_file_arg = DeclareLaunchArgument(
        'map',
        default_value=os.path.join(pkg_starbot_nav2, 'maps', 'room_best.yaml'), # 请确保你把建好的 .yaml 和 .pgm 放在 maps 目录下
        description='Full path to map yaml file to load'
    )

    # 你的自定义参数文件路径
    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value=os.path.join(pkg_starbot_nav2, 'config', 'nav2_params.yaml'),
        description='Full path to the ROS2 parameters file to use for all launched nodes'
    )

    # 是否使用仿真时间 (真实机器人设为 False)
    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation (Gazebo) clock if true'
    )

    # 2. 包含官方的 Nav2 Bringup Launch
    # 这会启动 amcl(定位), map_server(加载地图), controller, planner, behavior_tree 等所有节点
    nav2_bringup_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_nav2_bringup, 'launch', 'bringup_launch.py')
        ),
        launch_arguments={
            'map': LaunchConfiguration('map'),
            'params_file': LaunchConfiguration('params_file'),
            'use_sim_time': LaunchConfiguration('use_sim_time')
            # 'autostart': 'true',  # 自动进入 Active 状态
            # 'use_composition': 'True' # 建议开启组合节点以节省资源
        }.items()
    )

    rviz2_launch = launch_ros.actions.Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', os.path.join(pkg_starbot_nav2, 'config', 'nav2_default_view.rviz')],
        parameters=[{'use_sim_time': LaunchConfiguration('use_sim_time')}]
    )

    return LaunchDescription([
        map_file_arg,
        params_file_arg,
        use_sim_time_arg,
        nav2_bringup_launch,
        rviz2_launch,
    ])