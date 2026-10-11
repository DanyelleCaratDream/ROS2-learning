#include "rclcpp/rclcpp.hpp"
#include "human_node.h"

class EngineerNode : public HumanNode
{
public:
    EngineerNode(const std::string & node_name, const int &age, const std::string &name, const std::string &field);
    void introduce() const;

private:
    std::string field_;
};