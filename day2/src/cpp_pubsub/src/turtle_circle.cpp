#include <rclcpp/rclcpp.hpp>
#include "geometry_msgs/msg/twist.hpp"
#include <chrono>
using namespace std;

class TurtleCircleNode:public rclcpp::Node
{
private:
    rclcpp::TimerBase::SharedPtr timer_;
    rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr publisher_;

public:
    TurtleCircleNode(const string & nodename):Node(nodename)
    {
        publisher_=this->create_publisher<geometry_msgs::msg::Twist>("/turtle1/cmd_vel",10);
        timer_=this->create_wall_timer(1000ms,bind(&TurtleCircleNode::time_callback,this));
    };

    void time_callback()
    {
        auto msg=geometry_msgs::msg::Twist();
        msg.linear.x=1.5;
        msg.angular.z=-1.0;
        publisher_->publish(msg);
    };
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    auto node=make_shared<TurtleCircleNode>("turtle_circle");
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}