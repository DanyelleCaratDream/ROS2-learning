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
    std::shared_ptr<tf2_ros::StaticTransformBroadcaster> broadcaster_;

public:
    Static(const string &nodename):Node(nodename)
    {
        broadcaster_=std::make_shared<tf2_ros::StaticTransformBroadcaster>(this);
        this->publish();
    };
    void publish()
    {
        geometry_msgs::msg::TransformStamped transform;
        transform.header.stamp = this->get_clock()->now();
        transform.header.frame_id = "map";
        transform.child_frame_id = "target_point";
        transform.transform.translation.x = 5.0;
        transform.transform.translation.y = 3.0;
        transform.transform.translation.z = 0.0;
        tf2::Quaternion q;
        q.setRPY(0.0,0.0,60*M_PI/180.0);
        transform.transform.rotation=tf2::toMsg(q);
        this->broadcaster_->sendTransform(transform);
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