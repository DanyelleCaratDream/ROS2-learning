import launch
import launch_ros
from launch.actions import AppendEnvironmentVariable, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg_path = get_package_share_directory("fishbot_description")
    urdf_path = os.path.join(pkg_path, "urdf", "fishbot", "fishbot.urdf.xacro")
    world_path = os.path.join(pkg_path, "world", "justaworld.world")
    models_path = os.path.join(pkg_path, "models")

    action_declare_arg_model = launch.actions.DeclareLaunchArgument(
        name="model", default_value=str(urdf_path), description="模型文件路径"
    )
    action_declare_arg_world = launch.actions.DeclareLaunchArgument(
        name="world", default_value=str(world_path), description="Gazebo世界文件路径"
    )
    action_declare_arg_gui = launch.actions.DeclareLaunchArgument(
        name="gui", default_value="true", description="是否启动Gazebo界面"
    )
    action_declare_arg_server = launch.actions.DeclareLaunchArgument(
        name="server", default_value="true", description="是否启动Gazebo服务端"
    )
    action_declare_arg_nav_sensors = launch.actions.DeclareLaunchArgument(
        name="enable_nav_sensors", default_value="false",
        description="是否加载导航用雷达与碰撞传感器（默认关闭，旧演示不受影响）"
    )

    # 让Gazebo能找到包里的人脸展板模型
    action_append_model_path = AppendEnvironmentVariable(
        name="GAZEBO_MODEL_PATH", value=models_path
    )

    substitutions_robot_description = launch.substitutions.Command(
        [
            "xacro ",
            LaunchConfiguration("model"),
            " enable_nav_sensors:=",
            LaunchConfiguration("enable_nav_sensors"),
        ]
    )
    robot_description_value = launch_ros.parameter_descriptions.ParameterValue(
        substitutions_robot_description, value_type=str
    )

    action_robot_state_publisher = launch_ros.actions.Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{"robot_description": robot_description_value}],
        output="screen",
    )

    action_gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("gazebo_ros"),
                "launch",
                "gazebo.launch.py",
            )
        ),
        launch_arguments={
            "world": LaunchConfiguration("world"),
            "gui": LaunchConfiguration("gui"),
            "server": LaunchConfiguration("server"),
        }.items(),
    )

    action_spawn_entity = launch_ros.actions.Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=[
            "-topic", "robot_description",
            "-entity", "fishbot",
            "-x", "0.0",
            "-y", "0.0",
            "-z", "0.01",
        ],
        output="screen",
    )

    return launch.LaunchDescription([
        action_declare_arg_model,
        action_declare_arg_world,
        action_declare_arg_gui,
        action_declare_arg_server,
        action_declare_arg_nav_sensors,
        action_append_model_path,
        action_robot_state_publisher,
        action_gazebo,
        action_spawn_entity,
    ])
