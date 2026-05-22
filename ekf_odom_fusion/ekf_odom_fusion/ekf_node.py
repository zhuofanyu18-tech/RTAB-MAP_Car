"""
EKF Odometry Fusion Node — IMU-Trusted Version
订阅 /wheel_odom 和 /imu/data_raw，使用扩展卡尔曼滤波融合后发布 /odom。

改动说明：
- 降低轮式里程计观测噪声，显著提高 IMU 偏航角观测的可信度。
- 初始化时优先采用 IMU 的偏航角（若已有缓存）。
- 调整过程噪声，使速度估计更平滑。
"""

import math
import numpy as np

import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster
from rclpy.qos import QoSProfile, ReliabilityPolicy


def quat_to_yaw(q) -> float:
    siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
    cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
    return math.atan2(siny_cosp, cosy_cosp)


def yaw_to_quat(yaw: float):
    half = yaw * 0.5
    return 0.0, 0.0, math.sin(half), math.cos(half)


def normalize_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


class EKFFusionNode(Node):
    def __init__(self):
        super().__init__('ekf_odom_fusion_node')

        # ── 参数声明 ──────────────────────────────────────────────────────
        self.declare_parameter('odom_frame', 'odom')
        self.declare_parameter('base_frame', 'base_footprint')
        self.declare_parameter('publish_tf', True)

        # 过程噪声 Q 对角: x, y, yaw, vx, vy, vyaw
        self.declare_parameter('q_x',    0.01)
        self.declare_parameter('q_y',    0.01)
        self.declare_parameter('q_yaw',  0.005)
        self.declare_parameter('q_vx',   0.05)
        self.declare_parameter('q_vy',   0.05)
        self.declare_parameter('q_vyaw', 0.02)

        # 轮式里程计观测噪声 R_odom: x, y, yaw, vx, vy
        # ********** 调大噪声，表示不信任轮式里程计 **********
        self.declare_parameter('r_x',   0.2)   # 原来 0.05
        self.declare_parameter('r_y',   0.2)   # 原来 0.05
        self.declare_parameter('r_yaw', 0.5)   # 原来 0.1
        self.declare_parameter('r_vx',  0.2)   # 原来 0.05
        self.declare_parameter('r_vy',  0.2)   # 原来 0.05

        # IMU 姿态角观测噪声 (yaw only)
        # ********** 调小噪声，表示信任 IMU 偏航 **********
        self.declare_parameter('r_imu_yaw', 0.001)  # 原来 0.02

        self.odom_frame = self.get_parameter('odom_frame').value
        self.base_frame = self.get_parameter('base_frame').value
        self.publish_tf = self.get_parameter('publish_tf').value

        # ── EKF 状态初始化 ────────────────────────────────────────────────
        self.x = np.zeros(6)          # [x, y, yaw, vx, vy, vyaw]
        self.P = np.eye(6) * 1.0

        q_vals = [self.get_parameter(k).value for k in
                  ('q_x', 'q_y', 'q_yaw', 'q_vx', 'q_vy', 'q_vyaw')]
        self.Q = np.diag(q_vals)

        r_odom_vals = [self.get_parameter(k).value for k in
                       ('r_x', 'r_y', 'r_yaw', 'r_vx', 'r_vy')]
        self.R_odom = np.diag(r_odom_vals)

        self.H_odom = np.zeros((5, 6))
        for i in range(5):
            self.H_odom[i, i] = 1.0

        self.H_imu = np.zeros((1, 6))
        self.H_imu[0, 2] = 1.0
        self.R_imu = np.array([[self.get_parameter('r_imu_yaw').value]])

        # ── 运行时状态 ────────────────────────────────────────────────────
        self.initialized = False
        self.last_imu_time: float | None = None

        self.imu_wz = 0.0
        # 缓存 IMU 的偏航角，供初始化使用
        self.cached_imu_yaw = None

        # ── TF 广播 ───────────────────────────────────────────────────────
        self.tf_broadcaster = TransformBroadcaster(self)

        # ── 话题订阅 / 发布 ───────────────────────────────────────────────
        self.imu_sub = self.create_subscription(Imu, '/imu/data_raw', self.imu_callback, 10)
        # 创建一个 QoS 配置：深度 10，可靠性为 BEST_EFFORT（尽力而为）
        qos_profile = QoSProfile(depth=10,reliability=ReliabilityPolicy.BEST_EFFORT)

        # 创建订阅时传入这个配置
        self.odom_sub = self.create_subscription(Odometry, '/wheel_odom', self.odom_callback, qos_profile)
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)

        self.get_logger().info('EKF Odometry Fusion Node (IMU‑trusted) started.')

    # ── IMU 回调：缓存偏航，预测步 + IMU yaw 观测更新 ─────────────────────
    def imu_callback(self, msg: Imu):
        now = self._stamp_to_sec(msg.header.stamp)
        self.imu_wz = msg.angular_velocity.z

        # 缓存 IMU 偏航角，只要四元数有效就更新
        q = msg.orientation
        if abs(q.w) > 1e-6 or abs(q.z) > 1e-6:
            self.cached_imu_yaw = quat_to_yaw(q)

        if self.last_imu_time is None:
            self.last_imu_time = now
            return

        dt = now - self.last_imu_time
        self.last_imu_time = now

        if dt <= 0.0 or dt > 1.0:
            return

        if not self.initialized:
            return

        # 预测
        self._predict(dt)

        # IMU 偏航观测更新：现在只要有缓存偏航就更新（信任度更高）
        if self.cached_imu_yaw is not None:
            self._update_imu_yaw(self.cached_imu_yaw)
            self._publish(msg.header.stamp)

    # ── 轮式里程计回调：初始化（优先用 IMU 偏航） + 观测更新 ──────────────
    def odom_callback(self, msg: Odometry):
        ox   = msg.pose.pose.position.x
        oy   = msg.pose.pose.position.y
        oyaw = quat_to_yaw(msg.pose.pose.orientation)
        ovx  = msg.twist.twist.linear.x
        ovy  = msg.twist.twist.linear.y

        if not self.initialized:
            # 初始化：位置用里程计的位置，速度用里程计的速度，
            # 偏航优先采用 IMU 缓存的偏航（如果已有），否则用里程计的偏航
            init_yaw = self.cached_imu_yaw if self.cached_imu_yaw is not None else oyaw
            self.x = np.array([ox, oy, init_yaw, ovx, ovy, self.imu_wz])
            self.P = np.eye(6) * 1.0
            self.initialized = True
            self.get_logger().info(
                f'EKF initialized: x={ox:.3f} y={oy:.3f} yaw={math.degrees(init_yaw):.1f}° '
                f'(source: {"IMU" if self.cached_imu_yaw is not None else "wheels"})')
            return

        z_odom = np.array([ox, oy, oyaw, ovx, ovy])
        self._update_odom(z_odom)
        self._publish(msg.header.stamp)

    # ── EKF 预测步（与原版完全相同）────────────────────────────────────────
    def _predict(self, dt: float):
        x, y, yaw, vx, vy, vyaw = self.x
        cos_yaw = math.cos(yaw)
        sin_yaw = math.sin(yaw)
        wz = self.imu_wz

        x_new    = x + (vx * cos_yaw - vy * sin_yaw) * dt
        y_new    = y + (vx * sin_yaw + vy * cos_yaw) * dt
        yaw_new  = normalize_angle(yaw + wz * dt)
        vx_new   = vx
        vy_new   = vy
        vyaw_new = wz

        self.x = np.array([x_new, y_new, yaw_new, vx_new, vy_new, vyaw_new])

        F = np.eye(6)
        F[0, 2] = (-vx * sin_yaw - vy * cos_yaw) * dt
        F[0, 3] =  cos_yaw * dt
        F[0, 4] = -sin_yaw * dt
        F[1, 2] = ( vx * cos_yaw - vy * sin_yaw) * dt
        F[1, 3] =  sin_yaw * dt
        F[1, 4] =  cos_yaw * dt
        F[2, 5] =  dt

        self.P = F @ self.P @ F.T + self.Q

    # ── 更新步 A：轮式里程计（5维观测）── 噪声已调大，权重自然降低 ─────────
    def _update_odom(self, z: np.ndarray):
        z_pred = self.H_odom @ self.x
        innov = z - z_pred
        innov[2] = normalize_angle(innov[2])

        S = self.H_odom @ self.P @ self.H_odom.T + self.R_odom
        K = self.P @ self.H_odom.T @ np.linalg.inv(S)

        self.x = self.x + K @ innov
        self.x[2] = normalize_angle(self.x[2])

        I_KH = np.eye(6) - K @ self.H_odom
        self.P = I_KH @ self.P @ I_KH.T + K @ self.R_odom @ K.T

    # ── 更新步 B：IMU yaw（1维观测）── 噪声已调小，权重自然增大 ───────────
    def _update_imu_yaw(self, imu_yaw: float):
        z = np.array([imu_yaw])
        z_pred = self.H_imu @ self.x
        innov = z - z_pred
        innov[0] = normalize_angle(innov[0])

        S = self.H_imu @ self.P @ self.H_imu.T + self.R_imu
        K = self.P @ self.H_imu.T @ np.linalg.inv(S)

        self.x = self.x + K @ innov
        self.x[2] = normalize_angle(self.x[2])

        I_KH = np.eye(6) - K @ self.H_imu
        self.P = I_KH @ self.P @ I_KH.T + K @ self.R_imu @ K.T

    # ── 发布 /odom 和 TF ─────────────────────────────────────────────────
    def _publish(self, stamp):
        x, y, yaw, vx, vy, vyaw = self.x

        msg = Odometry()
        msg.header.stamp    = stamp
        msg.header.frame_id = self.odom_frame
        msg.child_frame_id  = self.base_frame

        msg.pose.pose.position.x = float(x)
        msg.pose.pose.position.y = float(y)
        msg.pose.pose.position.z = 0.0

        qx, qy, qz, qw = yaw_to_quat(float(yaw))
        msg.pose.pose.orientation.x = qx
        msg.pose.pose.orientation.y = qy
        msg.pose.pose.orientation.z = qz
        msg.pose.pose.orientation.w = qw

        msg.twist.twist.linear.x  = float(vx)
        msg.twist.twist.linear.y  = float(vy)
        msg.twist.twist.angular.z = float(vyaw)

        cov_p = [0.0] * 36
        cov_p[0]  = float(self.P[0, 0])
        cov_p[7]  = float(self.P[1, 1])
        cov_p[35] = float(self.P[2, 2])
        msg.pose.covariance = cov_p

        cov_t = [0.0] * 36
        cov_t[0]  = float(self.P[3, 3])
        cov_t[7]  = float(self.P[4, 4])
        cov_t[35] = float(self.P[5, 5])
        msg.twist.covariance = cov_t

        self.odom_pub.publish(msg)

        if self.publish_tf:
            tf = TransformStamped()
            tf.header.stamp    = stamp
            tf.header.frame_id = self.odom_frame
            tf.child_frame_id  = self.base_frame
            tf.transform.translation.x = float(x)
            tf.transform.translation.y = float(y)
            tf.transform.translation.z = 0.0
            tf.transform.rotation.x = qx
            tf.transform.rotation.y = qy
            tf.transform.rotation.z = qz
            tf.transform.rotation.w = qw
            self.tf_broadcaster.sendTransform(tf)

    @staticmethod
    def _stamp_to_sec(stamp) -> float:
        return stamp.sec + stamp.nanosec * 1e-9


def main(args=None):
    rclpy.init(args=args)
    node = EKFFusionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
