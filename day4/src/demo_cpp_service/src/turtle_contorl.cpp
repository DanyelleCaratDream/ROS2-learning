#include <rclcpp/rclcpp.hpp>
#include "geometry_msgs/msg/twist.hpp"
#include "turtlesim/msg/pose.hpp"
#include <chapt4_interfaces/srv/patrol.hpp>
#include <rcl_interfaces/msg/set_parameters_result.hpp>
using namespace std;
using Patrol=chapt4_interfaces::srv::Patrol;
using SetParametersResult=rcl_interfaces::msg::SetParametersResult;

class TurtleControlNode:public rclcpp::Node
{
private:
    OnSetParametersCallbackHandle::SharedPtr parameter_callback_handle_;
    rclcpp::Service<Patrol>::SharedPtr svc_;
    rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr publisher_;
    rclcpp::Subscription<turtlesim::msg::Pose>::SharedPtr Subscriber_;
    double target_x_{1.0};
    double target_y_{1.0};
    double k_{1.0};
    double max_speed_{3.0};

public:
    TurtleControlNode(const string &namenode):Node(namenode)
    {
        this->declare_parameter("key",1.0);
        this->declare_parameter("max_speed",1.0);
        this->get_parameter("key",k_);
        this->get_parameter("max_speed",max_speed_);
        parameter_callback_handle_=this->add_on_set_parameters_callback([&](const std::vector<rclcpp::Parameter> &parameters)->SetParametersResult
        {
            SetParametersResult result;
            result.successful=true;
            for (const auto &parameter : parameters)
            {
                RCLCPP_INFO(get_logger(),"更新参数值：%s=%f",parameter.get_name().c_str(),parameter.as_double());
                if (parameter.get_name()=="key")
                {
                    k_=parameter.as_double();
                }
                if (parameter.get_name()=="max_speed")
                {
                    max_speed_=parameter.as_double();
                }
            }
            return result;
        });
        svc_=this->create_service<Patrol>("Patrol",[&](const Patrol::Request::SharedPtr request,Patrol::Response::SharedPtr response)->void
        {
            if ((0<request->target_x&&request->target_x<12) && (0<request->target_y&&request->target_y<12))
            {
                this->target_x_=request->target_x;
                this->target_y_=request->target_y;
                response->result=Patrol::Response::SUCCESS;
            }else{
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