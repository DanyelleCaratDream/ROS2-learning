#include "human_node.h"


HumanNode::HumanNode(const std::string & node_name, const int &age, const std::string &name) : Node(node_name), age_(age), name_(name)
{
    RCLCPP_INFO(this->get_logger(), "Hello from human_node!");
}

void HumanNode::introduce()
{
    RCLCPP_INFO(this->get_logger(), "My name is %s and I am %d years old.", this->name_.c_str(), this->age_);
}