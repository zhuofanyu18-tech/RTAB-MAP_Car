from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, Command
from launch_ros.substitutions import FindPackageShare
from launch_ros.actions import Node

def generate_launch_description():
    """
    启动机器人状态发布器的Launch文件
    用于发布机器人的TF变换
    """
    
    # 定义参数
    urdf_model_arg = DeclareLaunchArgument(
        'urdf_model',
        default_value=PathJoinSubstitution([
            FindPackageShare('starbot_description'),
            'urdf',
            'starbot.urdf'
        ]),
        description='URDF模型文件的路径'
    )
    
    # 正确读取URDF文件内容
    robot_description_content = Command(['cat ', LaunchConfiguration('urdf_model')])
    
    # 机器人状态发布器节点
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description_content,
            'use_sim_time': False,  # 实体小车必须为False
            'publish_frequency': 50.0,
        }]
    )
    
    # 关节状态发布器节点（可选，用于固定模型）
    # 注意：实体小车的关节状态通常由硬件驱动发布
    joint_state_publisher_node = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        name='joint_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': False,
            'rate': 50,
            'source_list': [],  # 清空源列表，不订阅其他话题
        }]
    )
    
    return LaunchDescription([
        urdf_model_arg,
        robot_state_publisher_node,
        # joint_state_publisher_node,  # 实体小车通常不需要这个节点
    ])