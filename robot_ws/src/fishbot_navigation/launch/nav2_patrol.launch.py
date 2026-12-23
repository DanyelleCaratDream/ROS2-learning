import os

import launch
import launch_ros
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    nav_pkg = get_package_share_directory("fishbot_navigation")
    sim_launch = os.path.join(nav_pkg, "launch", "nav2_sim.launch.py")
    default_map = os.path.join(nav_pkg, "maps", "nav2_room.yaml")

    declare_gui = DeclareLaunchArgument("gui", default_value="true")
    declare_monitor = DeclareLaunchArgument("enable_monitor", default_value="true")
    declare_map = DeclareLaunchArgument("map", default_value=default_map)
    declare_params = DeclareLaunchArgument(
        "params_file", default_value=os.path.join(nav_pkg, "config", "nav2_params.yaml")
    )
    declare_board_x = DeclareLaunchArgument(
        "face_board_x", default_value="1.25", description="人脸板 map 坐标 x"
    )
    declare_board_y = DeclareLaunchArgument(
        "face_board_y", default_value="0.0", description="人脸板 map 坐标 y"
    )

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(sim_launch),
        launch_arguments={
            "gui": LaunchConfiguration("gui"),
            "map": LaunchConfiguration("map"),
            "params_file": LaunchConfiguration("params_file"),
        }.items(),
    )

    face_detect = launch_ros.actions.Node(
        package="demo_python_service",
        executable="face_detect_node",
        output="screen",
    )

    patrol_nav2 = launch_ros.actions.Node(
        package="fishbot_navigation",
        executable="patrol_nav2_server",
        output="screen",
        parameters=[{
            "face_board_x": ParameterValue(
                LaunchConfiguration("face_board_x"), value_type=float),
            "face_board_y": ParameterValue(
                LaunchConfiguration("face_board_y"), value_type=float),
        }],
    )

    status_publisher = launch_ros.actions.Node(
        package="status_publisher",
        executable="self_define_node",
        output="screen",
    )

    status_display = launch_ros.actions.Node(
        package="status_display",
        executable="sys_status_display",
        output="screen",
        condition=IfCondition(LaunchConfiguration("enable_monitor")),
    )

    return launch.LaunchDescription([
        declare_gui,
        declare_monitor,
        declare_map,
        declare_params,
        declare_board_x,
        declare_board_y,
        sim,
        face_detect,
        patrol_nav2,
        status_publisher,
        status_display,
    ])
