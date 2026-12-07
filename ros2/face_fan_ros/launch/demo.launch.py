"""Face fan demo.

  ros2 launch face_fan_ros demo.launch.py source:=sim              # no webcam, no board
  ros2 launch face_fan_ros demo.launch.py                          # webcam, no board
  ros2 launch face_fan_ros demo.launch.py port:=/dev/ttyACM0       # webcam + real fan
  ros2 launch face_fan_ros demo.launch.py camera:=http://172.20.0.1:8080/video port:=/dev/ttyACM0

Arguments: source (camera|sim), camera (index or stream URL), port (empty = dry run),
rviz (true|false), show_window (true|false: OpenCV window like face_fan.py).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory("face_fan_ros")
    with open(os.path.join(share, "urdf", "face_fan.urdf"), encoding="utf-8") as f:
        robot_description = f.read()
    params = os.path.join(share, "config", "face_fan.yaml")

    def text(name):     # keep "0" and "" as text, not numbers
        return ParameterValue(LaunchConfiguration(name), value_type=str)

    args = [
        DeclareLaunchArgument("source", default_value="camera", description="camera or sim"),
        DeclareLaunchArgument("camera", default_value="0", description="webcam index or stream URL"),
        DeclareLaunchArgument("port", default_value="", description="Mega serial port, empty = dry run"),
        DeclareLaunchArgument("rviz", default_value="true"),
        DeclareLaunchArgument("show_window", default_value="false"),
    ]

    return LaunchDescription(args + [
        Node(package="face_fan_ros", executable="face_detector", name="face_detector",
             output="screen",
             parameters=[params, {"source": text("source"),
                                  "camera": text("camera"),
                                  "show_window": LaunchConfiguration("show_window")}]),
        Node(package="face_fan_ros", executable="fan_controller", name="fan_controller",
             output="screen", parameters=[params]),
        Node(package="face_fan_ros", executable="mega_bridge", name="mega_bridge",
             output="screen",
             parameters=[params, {"port": text("port")}]),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": robot_description}]),
        Node(package="rviz2", executable="rviz2", name="rviz2",
             arguments=["-d", os.path.join(share, "rviz", "face_fan.rviz")],
             condition=IfCondition(LaunchConfiguration("rviz"))),
    ])
