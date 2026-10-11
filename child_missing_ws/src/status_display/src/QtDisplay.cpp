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
        show_str<<"==========我的宝贝们亮个相吧！！！==========\n"<<
                    "时间戳:\t"<<msg->stamp.sec<<"\n"<<
                    "名字:\t"<<msg->name<<"\n"<<
                    "团队名字:\t"<<msg->teamname<<"\n"<<
                    "生日:\t"<< msg->birthday<<"\n"<<
                    "星座:\t"<<msg->star_sign<<"\n"<<
                    "================================";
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
