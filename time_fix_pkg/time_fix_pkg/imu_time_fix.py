import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

class ImuTimeFixNode(Node):
    def __init__(self):
        super().__init__('imu_time_fix_node')
        
        # 声明参数 (默认值)
        self.declare_parameter('imu_topic_in', '/imu')  # 输入话题
        self.declare_parameter('imu_topic_out', '/imu')     # 输出话题
        
        # 获取参数值
        topic_in = self.get_parameter('imu_topic_in').value
        topic_out = self.get_parameter('imu_topic_out').value
        
        # 配置 QoS (Quality of Service)
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        
        # 创建订阅者和发布者
        self.sub = self.create_subscription(
            Imu,
            topic_in,
            self.imu_callback,
            qos_profile
        )
        
        self.pub = self.create_publisher(Imu, topic_out, 10)
        
        self.get_logger().info('IMU时间戳修复节点已启动')

    def imu_callback(self, msg):
        # 修复时间戳：使用电脑当前ROS时间替换IMU传来的旧时间
        msg.header.stamp = self.get_clock().now().to_msg()
        
        # 发布修复后的IMU数据
        self.pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = ImuTimeFixNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()