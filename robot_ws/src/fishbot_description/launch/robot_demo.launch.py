import launch
import launch_ros
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg_path = get_package_share_directory("fishbot_description")
    gazebo_launch_path = os.path.join(pkg_path, "launch", "gazebo.launch.py")

    action_declare_arg_gui = DeclareLaunchArgument(
        name="gui", default_value="true", description="是否启动Gazebo界面"
    )
    action_declare_arg_monitor = DeclareLaunchArgument(
        name="enable_monitor", default_value="true", description="是否启动状态监控界面"
    )

    action_gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gazebo_launch_path),
        launch_arguments={"gui": LaunchConfiguration("gui")}.items(),
    )

    action_face_detect_node = launch_ros.actions.Node(
        package="demo_python_service",
        executable="face_detect_node",
        output="screen",
    )

    action_patrol_action_server = launch_ros.actions.Node(
        package="demo_cpp_service",
        executable="patrol_action_server",
        output="screen",
    )

    action_status_publisher = launch_ros.actions.Node(
        package="status_publisher",
        executable="self_define_node",
        output="screen",
    )

    action_status_display = launch_ros.actions.Node(
        package="status_display",
        executable="sys_status_display",
        output="screen",
        condition=IfCondition(LaunchConfiguration("enable_monitor")),
    )

    return launch.LaunchDescription([
        action_declare_arg_gui,
        action_declare_arg_monitor,
        action_gazebo,
        action_face_detect_node,
        action_patrol_action_server,
        action_status_publisher,
        action_status_display,
    ])
