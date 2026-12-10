import launch
import launch_ros

def generate_launch_description():
    static=launch_ros.actions.Node(
        package='cpp_pkg',
        executable="static",
        output="log"
        )
    dynamic=launch_ros.actions.Node(
            package='cpp_pkg',
            executable="dynamic",
            output="log"
        )
    echo=launch_ros.actions.Node(
            package='cpp_pkg',
            executable="echo",
            output="log"
        )
    return launch.LaunchDescription(
        [
            static,
            dynamic,
            echo,
        ]
    )