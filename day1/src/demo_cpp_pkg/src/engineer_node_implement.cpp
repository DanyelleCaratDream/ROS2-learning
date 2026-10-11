#include "rclcpp/rclcpp.hpp"
#include "engineer_node.h"

int main(int argc, char **argv)
{
    rclcpp::init(argc, argv);
    auto node = std::make_shared<EngineerNode>("engineer_node01", 28, "Mark", "Software Engineering");
    node->introduce();
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}