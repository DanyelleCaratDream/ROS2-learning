#include <rclcpp/rclcpp.hpp>
#include "geometry_msgs/msg/twist.hpp"
#include "turtlesim/msg/pose.hpp"
#include <chapt4_interfaces/srv/patrol.hpp>
using Patrol=chapt4_interfaces::srv::Patrol;
using namespace std;


class TurtleControlNode:public rclcpp::Node
{
private:
    rclcpp::Service<Patrol>::SharedPtr srv_;
    rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr publisher_;
    rclcpp::Subscription<turtlesim::msg::Pose>::SharedPtr Subscriber_;
    double target_x_{1.0};
    double target_y_{1.0};
    double k_{1.0};
    double max_speed_{1.0};


public:
    TurtleControlNode(const string &namenode):Node(namenode)
    {
        srv_=this->create_service<Patrol>("Patrol",[&](const Patrol::Request::SharedPtr request, const Patrol::Response::SharedPtr response)->void
        {
            if ((0<request->target_x&&request->target_x<10)&&(0<request->target_y&&request->target_y<10))
            {
                this->target_x_=request->target_x;
                this->target_y_=request->target_y;
                response->result=Patrol::Response::SUCCESS;
            }
            else
            {
                response->result=Patrol::Response::FAIL;
            }
        });
        publisher_=this->create_publisher<geometry_msgs::msg::Twist>("/turtle1/cmd_vel",10);
        Subscriber_=this->create_subscription<turtlesim::msg::Pose>("/turtle1/pose",10,bind(&TurtleControlNode::on_pose_received_,this,placeholders::_1));
    };

    void on_pose_received_(const turtlesim::msg::Pose::SharedPtr pose)
    {
        auto current_x=pose->x;
        auto current_y=pose->y;
        RCLCPP_INFO(get_logger(),"当前：x=%f，y=%f",current_x,current_y);

        auto distance=sqrt(
            (target_x_-current_x)*(target_x_-current_x)+
            (target_y_-current_y)*(target_y_-current_y)
        );
        
        auto angle=atan2((target_y_-current_y),(target_x_-current_x))-pose->theta;
        auto msg=geometry_msgs::msg::Twist();
        if (distance>0.1)
        {
            if (fabs(angle)>0.2)
            {
                msg.angular.z=fabs(angle);
            }
            else{
                msg.linear.x=k_*distance;
            }
        }

        publisher_->publish(msg);
    }
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    auto node=make_shared<TurtleControlNode>("turtle_control");
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}