#include <rclcpp/rclcpp.hpp>
#include <chapt4_interfaces/srv/patrol.hpp>
#include <chrono>
#include <cstdlib>
#include <ctime>
using Patrol=chapt4_interfaces::srv::Patrol;
using namespace std;


class PatrolNode:public rclcpp::Node
{
private:
    rclcpp::Client<Patrol>::SharedPtr client_;
    rclcpp::TimerBase::SharedPtr timer_;

public:
    PatrolNode(const string &namenode):Node(namenode)
    {
        srand(time(NULL));                 // 随机种子只需要种一次
        client_=this->create_client<Patrol>("Patrol");
        timer_=this->create_wall_timer(3000ms,[&]()->void
        {
            while (!this->client_->wait_for_service(std::chrono::seconds(1)))
            {
                if (!rclcpp::ok())
                {
                    RCLCPP_ERROR(this->get_logger(),"等待服务上线过程中，rclcpp挂了，我退下了");
                    return;
                }
                RCLCPP_INFO(this->get_logger(),"等待服务上线中……");
            }

            auto request=std::make_shared<Patrol::Request>();
            request->target_x=rand() % 15;
            request->target_y=rand() % 15;
            RCLCPP_INFO(this->get_logger(),"准备好目标点%f,%f",request->target_x,request->target_y);

            this->client_->async_send_request(request,[&](rclcpp::Client<Patrol>::SharedFuture result_future)->void
            {
                auto response=result_future.get();
                if (response->result==Patrol::Response::SUCCESS)
                {
                    RCLCPP_INFO(this->get_logger(),"请求巡逻目标点成功！");
                }
                if (response->result==Patrol::Response::FAIL)
                {
                    RCLCPP_INFO(this->get_logger(),"请求巡逻目标点失败");
                }
            });

        });
    };
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    auto node=make_shared<PatrolNode>("PatrolNode");
    rclcpp::spin(node);
    rclcpp::shutdown();
    return 0;
}
