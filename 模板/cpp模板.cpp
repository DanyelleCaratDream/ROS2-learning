#include <rclcpp/rclcpp.hpp>
#include <string>
using namespace std;

class Static:public rclcpp::Node
{
private:

public:
    Static(const string &nodename):Node(nodename)
    {

    };
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    auto node=std::make_shared<Static>("Static");
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}