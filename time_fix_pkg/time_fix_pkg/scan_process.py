import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
import math

class ScanProcessNode(Node):
    def __init__(self):
        super().__init__('scan_process_node')
        
        # 1. 声明参数 (默认值)
        # 过滤范围：X轴(前后) [-0.25, 0.05], Y轴(左右) [-0.15, 0.15]
        self.declare_parameter('box_min_x', -0.40)
        self.declare_parameter('box_max_x', 0.10)
        self.declare_parameter('box_min_y', -0.28)
        self.declare_parameter('box_max_y', 0.28)
        self.declare_parameter('scan_topic_in', '/lidar/scan')  # 输入话题
        self.declare_parameter('scan_topic_out', '/scan')     # 输出话题
        
        # 获取参数值
        self.min_x = self.get_parameter('box_min_x').value
        self.max_x = self.get_parameter('box_max_x').value
        self.min_y = self.get_parameter('box_min_y').value
        self.max_y = self.get_parameter('box_max_y').value
        topic_in = self.get_parameter('scan_topic_in').value
        topic_out = self.get_parameter('scan_topic_out').value
        
        # 2. 配置 QoS (Quality of Service)
        # 这一步非常关键！雷达通常使用 Best Effort 发布，
        # 如果这里不设置为 Best Effort，你可能收不到任何消息。
        qos_profile = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )
        
        # 创建订阅者和发布者
        self.sub = self.create_subscription(
            LaserScan,
            topic_in,
            self.scan_callback,
            qos_profile
        )
        
        self.pub = self.create_publisher(LaserScan, topic_out, 10)
        
        self.get_logger().info('雷达处理节点已启动 (Python版)')
        self.get_logger().info(f'过滤范围: X[{self.min_x:.2f}, {self.max_x:.2f}], Y[{self.min_y:.2f}, {self.max_y:.2f}]')

    def scan_callback(self, msg):
        # =================步骤 1: 修复时间戳=================
        # 使用电脑当前ROS时间替换雷达传来的旧时间
        # msg.header.stamp = self.get_clock().now().to_msg()
        
        # =================步骤 2: 自身遮挡过滤=================
        # msg.ranges 在 Python 中通常是 array 或 list，我们需要修改它
        # 先转为 list 以便操作（如果原本是 tuple）
        ranges = list(msg.ranges)
        
        current_angle = msg.angle_min
        modified = False
        
        # 遍历所有数据点
        for i, r in enumerate(ranges):
            # 检查点是否有效
            if msg.range_min < r < msg.range_max and not math.isinf(r) and not math.isnan(r):
                # 极坐标 -> 笛卡尔坐标
                x = r * math.cos(current_angle)
                y = r * math.sin(current_angle)
                
                # 检查是否在“车身盒子”内
                if (self.min_x < x < self.max_x) and (self.min_y < y < self.max_y):
                    ranges[i] = float('inf') # 标记为无效（无限远）
                    modified = True
            
            # 更新角度
            current_angle += msg.angle_increment
            
        # 如果有数据被修改，写回 msg
        if modified:
            msg.ranges = ranges
            
        # =================步骤 3: 发布=================
        self.pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = ScanProcessNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()