import os

import launch
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    desc_pkg = get_package_share_directory("fishbot_description")
    nav_pkg = get_package_share_directory("fishbot_navigation")
    default_world = os.path.join(desc_pkg, "world", "nav2_room.world")
    default_map = os.path.join(nav_pkg, "maps", "nav2_room.yaml")
    default_params = os.path.join(nav_pkg, "config", "nav2_params.yaml")

    declare_gui = DeclareLaunchArgument(
        name="gui", default_value="true", description="是否启动Gazebo界面"
    )
    declare_world = DeclareLaunchArgument(
        name="world", default_value=default_world, description="导航场景世界文件"
    )
    declare_map = DeclareLaunchArgument(
        name="map", default_value=default_map, description="Nav2 地图 yaml"
    )
    declare_params = DeclareLaunchArgument(
        name="params_file",
        default_value=default_params,
        description="Nav2 参数文件",
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(desc_pkg, "launch", "gazebo.launch.py")
        ),
        launch_arguments={
            "world": LaunchConfiguration("world"),
            "gui": LaunchConfiguration("gui"),
            "enable_nav_sensors": "true",
        }.items(),
    )

    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("nav2_bringup"),
                "launch",
                "bringup_launch.py",
            )
        ),
        launch_arguments={
            "map": LaunchConfiguration("map"),
            "params_file": LaunchConfiguration("params_file"),
            "use_sim_time": "true",
            "autostart": "true",
        }.items(),
    )

    return launch.LaunchDescription([
        declare_gui,
        declare_world,
        declare_map,
        declare_params,
        gazebo,
        nav2,
    ])
