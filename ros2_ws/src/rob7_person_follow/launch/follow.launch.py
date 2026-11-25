"""Run the follower on the real robot:  QWEN_API_KEY=<key> ros2 launch rob7_person_follow follow.launch.py base_url:=https://<host>/v1

The camera pose and lens are not measured here: set cam_x_m, cam_height_m and hfov_deg to the robot's real values."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration as LC
from launch_ros.actions import Node


def generate_launch_description():
    args = dict(
        base_url=os.environ.get('QWEN_BASE_URL', ''),
        refs_dir=os.path.join(get_package_share_directory('rob7_person_follow'), 'refs', 'FemaleVisitor'),
        use_sim_time='false',
        image_topic='/camera/camera/color/image_raw',  # RealSense default; the sim used /camera/color/image_raw
        base_frame='base_link',
        cam_x_m='0.5', cam_height_m='0.55', hfov_deg='69.4')  # RealSense D435 colour; D455 is 90
    return LaunchDescription([
        *[DeclareLaunchArgument(k, default_value=v) for k, v in args.items()],
        Node(package='rob7_person_follow', executable='person_follow', output='screen',
             parameters=[{k: LC(k) for k in args}]),  # launch_ros parses '0.55' / 'false' into float / bool
    ])
