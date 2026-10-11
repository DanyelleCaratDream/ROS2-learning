#include "rclcpp/rclcpp.hpp"
#include "human_node.h"

int main(int argc, char **argv)
{
    rclcpp::init(argc, argv);
    auto node = std::make_shared<HumanNode>("human_node01", 30, "Alice");
    node->introduce();
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}