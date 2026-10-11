#include <rclcpp/rclcpp.hpp>

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  auto node = rclcpp::Node::make_shared("cpp_node01");
  RCLCPP_INFO(node->get_logger(), "Hello, ROS 2!");
  RCLCPP_WARN(node->get_logger(), "这里是C++，不用怀疑");
  rclcpp::spin(node);
  rclcpp::shutdown();
  return 0;
}