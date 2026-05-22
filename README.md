# 2d激光雷达的导航
1. ros2 launch starbot_bringup bringup.launch.py
2. ros2 launch starbot_bringup slam.launch.py 

3.保存地图
ros2 run nav2_map_server map_saver_cli -f src/starbot_nav2/maps/room_best

# 观看点云地图
rtabmap-databaseViewer ~/.ros/rtabmap_3d.db
# rtabmap建图的过程
ros2 launch realsense2_camera rs_launch.py align_depth.enable:=true
ros2 launch starbot_bringup bringup.launch.py
ros2 launch starbot_bringup rtabmap_mapping.launch.py
# 导航的过程
ros2 launch realsense2_camera rs_launch.py align_depth.enable:=true
ros2 launch starbot_bringup bringup.launch.py
ros2 launch starbot_bringup rtabmap_navigation.launch.py 

