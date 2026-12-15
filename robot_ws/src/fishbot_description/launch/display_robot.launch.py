import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    urdf_pkg_path=get_package_share_directory("fishbot_description")
    urdf_path=os.path.join(urdf_pkg_path,"urdf","first_robot.xacro")
    action_declare_arg_mode_path=launch.actions.DeclareLaunchArgument(
        name="model",default_value=str(urdf_path),description="模型文件路径"
    )

    substitutions_comment_result=launch.substitutions.Command(['xacro ',launch.substitutions.LaunchConfiguration('model')])
    robot_decription_value=launch_ros.parameter_descriptions.ParameterValue(substitutions_comment_result,value_type=str)

    action_robot_state_publisher=launch_ros.actions.Node(
        package='robot_state_publisher',
        executable="robot_state_publisher",
        parameters=[{'robot_description':robot_decription_value}],
        )

    action_joint_state_publisher=launch_ros.actions.Node(
        package='joint_state_publisher',
        executable="joint_state_publisher",
        )

    action_rviz_node=launch_ros.actions.Node(
        package='rviz2',
        executable="rviz2",
        )
    
    return launch.LaunchDescription([
        action_declare_arg_mode_path,
        action_robot_state_publisher,
        action_joint_state_publisher,
        action_rviz_node,
    ])