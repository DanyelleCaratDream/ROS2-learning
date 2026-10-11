#include "rclcpp/rclcpp.hpp"

class HumanNode : public rclcpp::Node
{
public:
    int age_;
    std::string name_;
    HumanNode(const std::string & node_name, const int &age, const std::string &name);

    void introduce();
};
