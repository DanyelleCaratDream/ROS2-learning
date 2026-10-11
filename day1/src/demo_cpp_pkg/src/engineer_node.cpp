#include "rclcpp/rclcpp.hpp"
#include "engineer_node.h"

EngineerNode::EngineerNode(const std::string & node_name, const int &age, const std::string &name, const std::string &field) : HumanNode(node_name, age, name), field_(field)
{
    RCLCPP_INFO(this->get_logger(), "Hello from engineer_node!");
}

void EngineerNode::introduce() const
{
    RCLCPP_INFO(this->get_logger(), "I am %s, %d years old, and I work in the field of %s.", this->name_.c_str(), this->age_, field_.c_str());
}