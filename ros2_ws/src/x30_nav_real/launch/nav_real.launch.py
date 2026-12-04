"""Nav2 only, for the real X30 (Humble). Localization, /lidar_points and /leg_odom come from the robot via the bridge.

  ros2 launch x30_nav_real nav_real.launch.py [odom_tf:=true] [lidar_tf:="x y z yaw pitch roll base_link lidar_frame"] [scan:=false] [rviz:=true]

Output: /cmd_vel (Twist). Chain: controller -> cmd_vel_nav -> velocity_smoother -> cmd_vel.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration as LC
from launch_ros.actions import Node

ROOT = get_package_share_directory("x30_nav_real")
PARAMS = os.path.join(ROOT, "config", "nav2_params.yaml")

TF = [("/tf", "tf"), ("/tf_static", "tf_static")]


def nav_node(pkg, exe, name, extra=()):
    return Node(package=pkg, executable=exe, name=name, output="screen",
                parameters=[PARAMS], remappings=TF + list(extra))


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("map", default_value=os.path.join(ROOT, "map", "jueying.yaml")),
        DeclareLaunchArgument("odom_tf", default_value="false",
                              description="true: build map->odom->base_link from /odom + /leg_odom. false: robot already publishes TF."),
        DeclareLaunchArgument("lidar_tf", default_value="",
                              description="'x y z yaw pitch roll base_link <cloud_frame>' if the cloud frame is not in TF"),
        DeclareLaunchArgument("scan", default_value="true", description="false if scan.launch.py runs elsewhere"),
        DeclareLaunchArgument("rviz", default_value="false"),

        Node(package="nav2_map_server", executable="map_server", name="map_server", output="screen",
             parameters=[PARAMS, {"yaml_filename": LC("map")}]),
        nav_node("nav2_controller", "controller_server", "controller_server", [("cmd_vel", "cmd_vel_nav")]),
        nav_node("nav2_smoother", "smoother_server", "smoother_server"),
        nav_node("nav2_planner", "planner_server", "planner_server"),
        nav_node("nav2_behaviors", "behavior_server", "behavior_server", [("cmd_vel", "cmd_vel_nav")]),
        nav_node("nav2_bt_navigator", "bt_navigator", "bt_navigator"),
        nav_node("nav2_waypoint_follower", "waypoint_follower", "waypoint_follower"),
        nav_node("nav2_velocity_smoother", "velocity_smoother", "velocity_smoother",
                 [("cmd_vel", "cmd_vel_nav"), ("cmd_vel_smoothed", "cmd_vel")]),
        nav_node("nav2_lifecycle_manager", "lifecycle_manager", "lifecycle_manager_navigation"),

        # No LaserScan on the robot: flatten /lidar_points into /scan (scan:=false if it runs elsewhere).
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(ROOT, "launch", "scan.launch.py")),
                                 launch_arguments={"lidar_tf": LC("lidar_tf")}.items(), condition=IfCondition(LC("scan"))),

        Node(package="x30_nav_real", executable="odom_tf.py", name="odom_tf", output="screen",
             condition=IfCondition(LC("odom_tf"))),
        Node(package="rviz2", executable="rviz2", name="rviz2", condition=IfCondition(LC("rviz"))),
    ])
