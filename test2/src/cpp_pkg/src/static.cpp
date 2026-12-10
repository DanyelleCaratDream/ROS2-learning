#include <rclcpp/rclcpp.hpp>
#include <string>
#include "geometry_msgs/msg/transform_stamped.hpp"
#include "tf2/LinearMath/Quaternion.hpp"
#include "tf2_geometry_msgs/tf2_geometry_msgs.hpp"
#include "tf2_ros/static_transform_broadcaster.h"
using namespace std;

class Static:public rclcpp::Node
{
private:
    std::shared_ptr<tf2_ros::StaticTransformBroadcaster> static_;
public:
    Static(const string &nodename):Node(nodename)
    {
        static_=std::make_shared<tf2_ros::StaticTransformBroadcaster>(this);
        this->publish();
    };
    void publish()
    {
        auto tf=geometry_msgs::msg::TransformStamped();
        tf.header.stamp=this->get_clock()->now();
        tf.header.frame_id="grandfather";
        tf.child_frame_id="father";
        tf.transform.translation.x = 5.0;
        tf.transform.translation.y = 3.0;
        tf.transform.translation.z = 0.0;
        tf2::Quaternion q;
        q.setRPY(0.0,0.0,60*M_PI/180.0);
        tf.transform.rotation=tf2::toMsg(q);
        this->static_->sendTransform(tf);
        RCLCPP_INFO(get_logger(),"正在发布静态TF");
    }
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    auto node=std::make_shared<Static>("Static");
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}