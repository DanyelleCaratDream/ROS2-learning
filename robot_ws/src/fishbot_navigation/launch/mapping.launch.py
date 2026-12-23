import os

import launch
import launch_ros
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    desc_pkg = get_package_share_directory("fishbot_description")
    nav_pkg = get_package_share_directory("fishbot_navigation")
    world_path = os.path.join(desc_pkg, "world", "nav2_room.world")
    slam_params = os.path.join(nav_pkg, "config", "slam_toolbox_mapping.yaml")

    declare_gui = DeclareLaunchArgument(
        name="gui", default_value="true", description="是否启动Gazebo界面"
    )
    declare_world = DeclareLaunchArgument(
        name="world", default_value=world_path, description="导航房间世界文件"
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

    slam = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("slam_toolbox"),
                "launch",
                "online_async_launch.py",
            )
        ),
        launch_arguments={
            "slam_params_file": slam_params,
            "use_sim_time": "true",
        }.items(),
    )

    return launch.LaunchDescription([
        declare_gui,
        declare_world,
        gazebo,
        slam,
    ])
