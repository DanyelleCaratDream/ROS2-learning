#include <rclcpp/rclcpp.hpp>
#include <string>
#include "geometry_msgs/msg/transform_stamped.hpp"
#include "tf2/LinearMath/Quaternion.hpp"
#include "tf2_geometry_msgs/tf2_geometry_msgs.hpp"
#include "tf2_ros/transform_listener.h"
#include "tf2_ros/buffer.h"
#include "tf2/utils.h"
#include <chrono>
using namespace std;

class Listener:public rclcpp::Node
{
private:
    std::shared_ptr<tf2_ros::Buffer> buffer_;
    std::shared_ptr<tf2_ros::TransformListener> listener_;
    rclcpp::TimerBase::SharedPtr timer_;
public:
    Listener(const string &nodename):Node(nodename)
    {
        buffer_=std::make_shared<tf2_ros::Buffer>(this->get_clock());
        listener_=std::make_shared<tf2_ros::TransformListener>(*buffer_,this);
        timer_=this->create_wall_timer(2s,bind(&Listener::receive,this));
    };
    void receive()
    {
        try
        {
            auto tf=buffer_->lookupTransform("grandfather","child",this->get_clock()->now(),rclcpp::Duration::from_seconds(1.0f));
            auto translation=tf.transform.translation;
            auto rotation=tf.transform.rotation;
            double y,p,r;
            tf2::getEulerYPR(rotation,y,p,r);
            RCLCPP_INFO(get_logger(),"平移：%f, %f, %f",translation.x,translation.y,translation.z);
            RCLCPP_INFO(get_logger(),"旋转：%f, %f, %f",y,p,r);
        }
        catch (const std::exception &e)
        {
            RCLCPP_WARN(get_logger(),"出错，原因：%s",e.what());
        }
    }
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    auto node=std::make_shared<Listener>("Listener");
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}