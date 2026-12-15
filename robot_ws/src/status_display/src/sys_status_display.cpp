#include <QApplication>
#include <QLabel>
#include <QString>
#include <rclcpp/rclcpp.hpp>
#include <status_interfaces/msg/system_status.hpp>
using SystemStatus=status_interfaces::msg::SystemStatus;
using namespace std;

class SysStatusDisplay:public rclcpp::Node
{
private:
    rclcpp::Subscription<SystemStatus>::SharedPtr sub_;
    std::shared_ptr<QLabel> label_;
public:
    SysStatusDisplay():Node("sys_status_display")
    {
        label_=std::make_shared<QLabel>();
        sub_=this->create_subscription<SystemStatus>("sys_status",10,[&](const SystemStatus::SharedPtr msg)->void
        {
            label_->setText(get_qstr_from_msg(msg));
        });
        label_->setText(get_qstr_from_msg(std::make_shared<SystemStatus>()));
        label_->show();
    };
    QString get_qstr_from_msg(const SystemStatus::SharedPtr msg)
    {
        stringstream show_str;
        show_str<<"==========状态可视化显示工具==========\n"<<
                    "数据 时间:\t"<<msg->stamp.sec<<"\ts\n"<<
                    "主机名字:\t"<<msg->host_name<<"\t\n"<<
                    "CPU 使用率:\t"<<msg->cpu_percent<<"\t%\n"<<
                    "内存使用率:\t"<< msg->memory_percent<<"\t%\n"<<
                    "内存总大小:\t"<<msg->memory_total<<"\tMB\n"<<
                    "剩余有效内存:\t"<< msg->memory_available<<"\tMB\n"<<
                    "网络发送量:\t"<<msg->net_sent <<"\tMB\n"<<
                    "网络接受量:\t"<< msg->net_recv <<"\tMB\n"<<
                    "机器人状态:\t"<< msg->robot_state <<"\n"<<
                    "=============================";
        return QString::fromStdString(show_str.str());
    };
};

int main(int argc,char* argv[])
{
    rclcpp::init(argc,argv);
    QApplication app(argc,argv);
    auto node=make_shared<SysStatusDisplay>();
    thread spin_thread([&]()->void
    {
        rclcpp::spin(node);
    });
    spin_thread.detach();
    app.exec();
    return 0;
}