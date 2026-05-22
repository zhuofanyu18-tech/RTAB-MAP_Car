#!/usr/bin/env python3
# time_fix_pkg/time_fix_node.py
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from sensor_msgs.msg import LaserScan
import time

class TimeFixNode(Node):
    def __init__(self):
        super().__init__('time_fix_node')
        
        # 获取参数
        self.declare_parameter('input_topic', '/lidar/scan')
        self.declare_parameter('output_topic', '/scan')
        self.declare_parameter('log_offset', False)
        
        input_topic = self.get_parameter('input_topic').value
        output_topic = self.get_parameter('output_topic').value
        log_offset = self.get_parameter('log_offset').value
        
        # 配置QoS以匹配雷达数据
        qos_profile = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE,
            history=rclpy.qos.QoSHistoryPolicy.KEEP_LAST
        )
        
        # 订阅原始雷达话题
        self.subscription = self.create_subscription(
            LaserScan,
            input_topic,
            self.scan_callback,
            qos_profile
        )
        
        # 发布修正后的话题
        self.publisher = self.create_publisher(
            LaserScan,
            output_topic,
            qos_profile
        )
        
        # 统计信息
        self.msg_count = 0
        self.total_offset = 0.0
        
        self.get_logger().info(f'时间戳修正节点已启动')
        self.get_logger().info(f'订阅话题: {input_topic}')
        self.get_logger().info(f'发布话题: {output_topic}')
        
    def scan_callback(self, msg):
        # 保存原始时间戳用于计算偏移
        original_stamp = msg.header.stamp
        original_time = original_stamp.sec + original_stamp.nanosec * 1e-9
        
        # 修正时间戳为当前时间
        current_time = self.get_clock().now()
        msg.header.stamp = current_time.to_msg()
        
        # 计算时间偏移
        current_seconds = current_time.seconds_nanoseconds()[0]
        current_nanosec = current_time.seconds_nanoseconds()[1]
        current_time_float = current_seconds + current_nanosec * 1e-9
        time_offset = current_time_float - original_time
        
        # 更新统计
        self.msg_count += 1
        self.total_offset += time_offset
        
        # 可选：记录时间偏移
        if self.get_parameter('log_offset').value:
            if self.msg_count % 100 == 0:  # 每100条消息记录一次
                avg_offset = self.total_offset / self.msg_count
                self.get_logger().info(
                    f'消息数量: {self.msg_count}, '
                    f'当前偏移: {time_offset:.3f}秒, '
                    f'平均偏移: {avg_offset:.3f}秒'
                )
        
        # 发布修正后的消息
        self.publisher.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = TimeFixNode()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()