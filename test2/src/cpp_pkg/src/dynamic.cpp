#include <rclcpp/rclcpp.hpp>
#include <string>
#include "geometry_msgs/msg/transform_stamped.hpp"
#include "tf2/LinearMath/Quaternion.hpp"
#include "tf2_geometry_msgs/tf2_geometry_msgs.hpp"
#include "tf2_ros/transform_broadcaster.h"
#include <chrono>
using namespace std;

class Dynamic:public rclcpp::Node
{
private:
    std::shared_ptr<tf2_ros::TransformBroadcaster> dynamic_;
    rclcpp::TimerBase::SharedPtr timer_;
public:
    Dynamic(const string &nodename):Node(nodename)
    {
        dynamic_=std::make_shared<tf2_ros::TransformBroadcaster>(this);
        timer_=this->create_wall_timer(2s,bind(&Dynamic::publish,this));
    };
    void publish()
    {
        auto tf=geometry_msgs::msg::TransformStamped();
        tf.header.stamp=this->get_clock()->now();
        tf.header.frame_id="father";
        tf.child_frame_id="child";
        tf.transform.translation.x = 1.0;
        tf.transform.translation.y = 1.0;
        tf.transform.translation.z = 0.0;
        tf2::Quaternion q;
        q.setRPY(0.0,0.0,0.0);
        tf.transform.rotation=tf2::toMsg(q);
        this->dynamic_->sendTransform(tf);
        RCLCPP_INFO(get_logger(),"正在发布动态TF");
    }
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    auto node=std::make_shared<Dynamic>("Dynamic");
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}