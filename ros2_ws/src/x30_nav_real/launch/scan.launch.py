"""/lidar_points -> /scan (+ optional static cloud-frame TF). Included by nav_real.launch.py; run it on its own
(on the Pi) with nav_real.launch.py scan:=false to keep the raw point cloud off the network."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration as LC
from launch_ros.actions import Node

SCAN = os.path.join(get_package_share_directory("x30_nav_real"), "config", "scan.yaml")


def lidar_tf(context):
    args = LC("lidar_tf").perform(context).split()
    if not args:
        return []
    return [Node(package="tf2_ros", executable="static_transform_publisher", name="lidar_tf", arguments=args)]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("lidar_tf", default_value="",
                              description="'x y z yaw pitch roll base_link <cloud_frame>' if the cloud frame is not in TF"),
        Node(package="pointcloud_to_laserscan", executable="pointcloud_to_laserscan_node", name="pointcloud_to_laserscan",
             output="screen", parameters=[SCAN], remappings=[("cloud_in", "/lidar_points"), ("scan", "/scan")]),
        OpaqueFunction(function=lidar_tf),
    ])
