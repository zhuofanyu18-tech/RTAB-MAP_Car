ros2 launch realsense2_camera rs_launch.py align_depth.enable:=true

ros2 run realsense_bringup circle_tracker

ros2 run rqt_reconfigure rqt_reconfigure