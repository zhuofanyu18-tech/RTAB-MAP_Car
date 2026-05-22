import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from cv_bridge import CvBridge
import cv2
import numpy as np

# 导入 YOLO 库
from ultralytics import YOLO

class YoloTracker(Node):
    def __init__(self):
        super().__init__('yolo_tracker')
        self.bridge = CvBridge()
        
        # --- 模型加载区 ---
        # 请将这里的路径替换为你实际训练好的枝干检测模型路径
        model_path = '/home/yu/starbot_ws/src/realsense_bringup/config/stem_best.pt'
        self.get_logger().info(f"Loading YOLO model from {model_path}...")
        self.model = YOLO(model_path) 
        self.get_logger().info("YOLO model loaded successfully.")

        # --- 订阅话题 ---
        self.image_sub = self.create_subscription(Image, '/camera/camera/color/image_raw', self.image_callback, 10)
        self.depth_sub = self.create_subscription(Image, '/camera/camera/aligned_depth_to_color/image_raw', self.depth_callback, 10)
        self.info_sub = self.create_subscription(CameraInfo, '/camera/camera/color/camera_info', self.info_callback, 10)
        
        self.latest_depth_img = None
        self.intrinsics = None

    def info_callback(self, msg):
        self.intrinsics = msg.k

    def depth_callback(self, msg):
        # 接收对齐后的深度图 (单位: 毫米)
        self.latest_depth_img = self.bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')

    def image_callback(self, msg):
        if self.latest_depth_img is None or self.intrinsics is None:
            return

        # 转换图像格式
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")

        # --- YOLO 推理核心 ---
        # 传入当前帧进行预测，为了在 NUC 上提高速度，可以适当降低 imgsz
        results = self.model.predict(source=frame, conf=0.5, show=False, verbose=False)

        if len(results) > 0:
            boxes = results[0].boxes
            for box in boxes:
                # 获取边界框坐标 (左上角和右下角)
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])
                cls_name = self.model.names[int(box.cls[0])]

                # 计算边界框的中心点作为测距基准点
                u = int((x1 + x2) / 2)
                v = int((y1 + y2) / 2)

                # 越界检查
                if v < self.latest_depth_img.shape[0] and u < self.latest_depth_img.shape[1]:
                    depth_value = self.latest_depth_img[v, u]
                    
                    # 绘制边界框
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 165, 0), 2)
                    
                    # --- 深度提取与三维计算 ---
                    if depth_value == 0 or depth_value < 170: 
                        # 深度无效或过近 (由于 RealSense 盲区)
                        cv2.circle(frame, (u, v), 4, (0, 0, 255), -1) # 红点表示无效
                        cv2.putText(frame, f"{cls_name} (Invalid Depth)", (x1, y1 - 10), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                    else:
                        # 深度正常，计算相机的 3D 坐标
                        z = float(depth_value) / 1000.0
                        x = (u - self.intrinsics[2]) * z / self.intrinsics[0]
                        y = (v - self.intrinsics[5]) * z / self.intrinsics[4]
                        
                        cv2.circle(frame, (u, v), 4, (0, 255, 0), -1) # 绿点表示有效中心
                        info_text = f"{cls_name} X:{x:.2f} Y:{y:.2f} Z:{z:.2f}m"
                        cv2.putText(frame, info_text, (x1, y1 - 10), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        # 显示画面
        cv2.imshow("YOLO 3D Tracker", frame)
        cv2.waitKey(1)

def main():
    rclpy.init()
    node = YoloTracker()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()