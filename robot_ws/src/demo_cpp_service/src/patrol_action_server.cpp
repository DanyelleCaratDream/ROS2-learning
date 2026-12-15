#include <rclcpp/rclcpp.hpp>
#include <rclcpp_action/rclcpp_action.hpp>
#include "geometry_msgs/msg/twist.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "sensor_msgs/msg/image.hpp"
#include "std_msgs/msg/string.hpp"
#include <chapt4_interfaces/action/patrol.hpp>
#include <chapt4_interfaces/srv/face_detector.hpp>
#include <atomic>
#include <cstdio>
#include <chrono>
#include <cmath>
#include <mutex>
#include <string>
#include <thread>
using namespace std;
using Patrol = chapt4_interfaces::action::Patrol;
using GoalHandlePatrol = rclcpp_action::ServerGoalHandle<Patrol>;
using FaceDetector = chapt4_interfaces::srv::FaceDetector;

class PatrolActionServer : public rclcpp::Node
{
private:
    rclcpp_action::Server<Patrol>::SharedPtr action_server_;
    rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr cmd_vel_pub_;
    rclcpp::Publisher<std_msgs::msg::String>::SharedPtr robot_state_pub_;
    rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr odom_sub_;
    rclcpp::Subscription<sensor_msgs::msg::Image>::SharedPtr image_sub_;
    rclcpp::Client<FaceDetector>::SharedPtr face_client_;
    rclcpp::CallbackGroup::SharedPtr callback_group_;

    mutex data_mutex_;
    double current_x_{0.0};
    double current_y_{0.0};
    double current_yaw_{0.0};
    bool odom_received_{false};
    sensor_msgs::msg::Image::ConstSharedPtr last_image_;
    atomic<bool> active_goal_{false};

    double key_{1.0};
    double max_speed_{1.0};
    double max_angular_speed_{1.0};
    double goal_tolerance_{0.2};
    double timeout_{30.0};
    double world_limit_{5.0};
    double heading_threshold_{0.2};

public:
    PatrolActionServer(const string & nodename) : Node(nodename)
    {
        this->declare_parameter("key", 1.0);
        this->declare_parameter("max_speed", 1.0);
        this->declare_parameter("max_angular_speed", 1.0);
        this->declare_parameter("goal_tolerance", 0.2);
        this->declare_parameter("timeout", 30.0);
        this->declare_parameter("world_limit", 5.0);
        this->declare_parameter("heading_threshold", 0.2);
        this->get_parameter("key", key_);
        this->get_parameter("max_speed", max_speed_);
        this->get_parameter("max_angular_speed", max_angular_speed_);
        this->get_parameter("goal_tolerance", goal_tolerance_);
        this->get_parameter("timeout", timeout_);
        this->get_parameter("world_limit", world_limit_);
        this->get_parameter("heading_threshold", heading_threshold_);

        callback_group_ = this->create_callback_group(rclcpp::CallbackGroupType::Reentrant);

        cmd_vel_pub_ = this->create_publisher<geometry_msgs::msg::Twist>("/cmd_vel", 10);
        robot_state_pub_ = this->create_publisher<std_msgs::msg::String>("/robot_state", 10);

        rclcpp::SubscriptionOptions sub_options;
        sub_options.callback_group = callback_group_;
        odom_sub_ = this->create_subscription<nav_msgs::msg::Odometry>(
            "/odom", 10,
            bind(&PatrolActionServer::on_odom_received, this, placeholders::_1),
            sub_options);
        image_sub_ = this->create_subscription<sensor_msgs::msg::Image>(
            "/camera/image_raw", rclcpp::SensorDataQoS(),
            bind(&PatrolActionServer::on_image_received, this, placeholders::_1),
            sub_options);

        face_client_ = this->create_client<FaceDetector>(
            "FaceDetector", rmw_qos_profile_services_default, callback_group_);

        action_server_ = rclcpp_action::create_server<Patrol>(
            this, "patrol",
            bind(&PatrolActionServer::handle_goal, this, placeholders::_1, placeholders::_2),
            bind(&PatrolActionServer::handle_cancel, this, placeholders::_1),
            bind(&PatrolActionServer::handle_accepted, this, placeholders::_1),
            rcl_action_server_get_default_options(),
            callback_group_);

        publish_robot_state("IDLE 等待目标点");
        RCLCPP_INFO(this->get_logger(), "巡逻Action服务端启动，等待目标点");
    }

    rclcpp_action::GoalResponse handle_goal(
        const rclcpp_action::GoalUUID & uuid,
        shared_ptr<const Patrol::Goal> goal)
    {
        (void)uuid;
        if (active_goal_) {
            RCLCPP_WARN(this->get_logger(), "当前还有任务未结束，拒绝新目标");
            return rclcpp_action::GoalResponse::REJECT;
        }
        RCLCPP_INFO(
            this->get_logger(), "收到目标点：(%.2f, %.2f) 容差=%.2f 超时=%.1f",
            goal->target_x, goal->target_y, goal->tolerance, goal->timeout_sec);
        return rclcpp_action::GoalResponse::ACCEPT_AND_EXECUTE;
    }

    rclcpp_action::CancelResponse handle_cancel(const shared_ptr<GoalHandlePatrol> goal_handle)
    {
        (void)goal_handle;
        RCLCPP_INFO(this->get_logger(), "收到取消目标请求");
        return rclcpp_action::CancelResponse::ACCEPT;
    }

    void handle_accepted(const shared_ptr<GoalHandlePatrol> goal_handle)
    {
        // 放到独立线程执行，避免阻塞odom回调和取消请求
        active_goal_ = true;
        thread([this, goal_handle]() { this->execute(goal_handle); }).detach();
    }

    void on_odom_received(const nav_msgs::msg::Odometry::SharedPtr odom)
    {
        auto q = odom->pose.pose.orientation;
        double siny_cosp = 2.0 * (q.w * q.z + q.x * q.y);
        double cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z);
        double yaw = atan2(siny_cosp, cosy_cosp);
        lock_guard<mutex> lock(data_mutex_);
        current_x_ = odom->pose.pose.position.x;
        current_y_ = odom->pose.pose.position.y;
        current_yaw_ = yaw;
        odom_received_ = true;
    }

    void on_image_received(const sensor_msgs::msg::Image::SharedPtr image)
    {
        lock_guard<mutex> lock(data_mutex_);
        last_image_ = image;
    }

    static double normalize_angle(double angle)
    {
        while (angle > M_PI) {
            angle -= 2.0 * M_PI;
        }
        while (angle <= -M_PI) {
            angle += 2.0 * M_PI;
        }
        return angle;
    }

    static double clamp_speed(double value, double limit)
    {
        if (value > limit) {
            return limit;
        }
        if (value < -limit) {
            return -limit;
        }
        return value;
    }

    void publish_cmd_vel(double linear_x, double angular_z)
    {
        auto msg = geometry_msgs::msg::Twist();
        msg.linear.x = linear_x;
        msg.angular.z = angular_z;
        cmd_vel_pub_->publish(msg);
    }

    void publish_robot_state(const string & state)
    {
        auto msg = std_msgs::msg::String();
        msg.data = state;
        robot_state_pub_->publish(msg);
    }

    void execute(const shared_ptr<GoalHandlePatrol> goal_handle)
    {
        auto goal = goal_handle->get_goal();
        auto result = std::make_shared<Patrol::Result>();

        double target_x = goal->target_x;
        double target_y = goal->target_y;
        double tolerance = goal->tolerance > 0.0f ? goal->tolerance : goal_tolerance_;
        double timeout = goal->timeout_sec > 0.0f ? goal->timeout_sec : timeout_;

        auto finish_with = [&](const string & message,
            rclcpp_action::ResultCode action_code)
        {
            active_goal_ = false;
            publish_cmd_vel(0.0, 0.0);
            publish_robot_state(message);
            RCLCPP_INFO(this->get_logger(), "%s", message.c_str());
            if (action_code == rclcpp_action::ResultCode::SUCCEEDED) {
                goal_handle->succeed(result);
            } else if (action_code == rclcpp_action::ResultCode::CANCELED) {
                goal_handle->canceled(result);
            } else {
                goal_handle->abort(result);
            }
        };

        if (isnan(target_x) || isnan(target_y) ||
            fabs(target_x) > world_limit_ || fabs(target_y) > world_limit_)
        {
            result->result = Patrol::Result::INVALID_TARGET;
            result->final_distance = 0.0;
            result->elapsed_time = 0.0;
            result->detect_number = 0;
            result->detect_use_time = 0.0;
            result->message = "目标点超出可活动范围，任务无效";
            finish_with(result->message,
                rclcpp_action::ResultCode::ABORTED);
            return;
        }

        auto start_time = chrono::steady_clock::now();
        auto last_feedback_time = start_time - chrono::milliseconds(200);
        double distance = 0.0;
        double heading_error = 0.0;

        RCLCPP_INFO(this->get_logger(), "开始前往目标点：(%.2f, %.2f)", target_x, target_y);

        rclcpp::Rate loop_rate(20);
        while (rclcpp::ok()) {
            auto now = chrono::steady_clock::now();
            double elapsed = chrono::duration<double>(now - start_time).count();

            if (goal_handle->is_canceling()) {
                result->result = Patrol::Result::CANCELED;
                result->final_distance = static_cast<float>(distance);
                result->elapsed_time = static_cast<float>(elapsed);
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "目标已取消";
                finish_with(result->message,
                    rclcpp_action::ResultCode::CANCELED);
                return;
            }

            double x, y, yaw;
            bool odom_ready;
            {
                lock_guard<mutex> lock(data_mutex_);
                x = current_x_;
                y = current_y_;
                yaw = current_yaw_;
                odom_ready = odom_received_;
            }

            if (!odom_ready) {
                publish_cmd_vel(0.0, 0.0);
                if (elapsed > timeout) {
                    result->result = Patrol::Result::TIMEOUT;
                    result->final_distance = 0.0;
                    result->elapsed_time = static_cast<float>(elapsed);
                    result->detect_number = 0;
                    result->detect_use_time = 0.0;
                    result->message = "等待里程计数据超时";
                    finish_with(result->message,
                        rclcpp_action::ResultCode::ABORTED);
                    return;
                }
                loop_rate.sleep();
                continue;
            }

            double dx = target_x - x;
            double dy = target_y - y;
            distance = sqrt(dx * dx + dy * dy);
            double target_yaw = atan2(dy, dx);
            heading_error = normalize_angle(target_yaw - yaw);

            if (distance <= tolerance) {
                break;
            }

            if (elapsed > timeout) {
                result->result = Patrol::Result::TIMEOUT;
                result->final_distance = static_cast<float>(distance);
                result->elapsed_time = static_cast<float>(elapsed);
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "到达目标点超时";
                finish_with(result->message,
                    rclcpp_action::ResultCode::ABORTED);
                return;
            }

            if (chrono::duration<double>(now - last_feedback_time).count() >= 0.1) {
                auto feedback = std::make_shared<Patrol::Feedback>();
                feedback->current_x = static_cast<float>(x);
                feedback->current_y = static_cast<float>(y);
                feedback->remaining_distance = static_cast<float>(distance);
                feedback->heading_error = static_cast<float>(heading_error);
                goal_handle->publish_feedback(feedback);
                last_feedback_time = now;

                char state_buf[128];
                snprintf(
                    state_buf, sizeof(state_buf),
                    "MOVING 目标(%.2f,%.2f) 剩余距离%.2fm", target_x, target_y, distance);
                publish_robot_state(state_buf);
            }

            double linear_x = 0.0;
            double angular_z = 0.0;
            if (fabs(heading_error) > heading_threshold_) {
                // 原地转向，角速度带符号并限幅
                angular_z = clamp_speed(1.5 * heading_error, max_angular_speed_);
            } else {
                // 对准目标后前进，按距离比例减速并限速
                linear_x = clamp_speed(key_ * distance, max_speed_);
                angular_z = clamp_speed(1.0 * heading_error, max_angular_speed_);
            }
            publish_cmd_vel(linear_x, angular_z);
            loop_rate.sleep();
        }

        // 到达目标点，先停车
        publish_cmd_vel(0.0, 0.0);
        publish_robot_state("DETECTING 到达目标点，正在视觉检测");
        RCLCPP_INFO(this->get_logger(), "到达目标点，开始视觉检测");

        result->detect_number = 0;
        result->detect_use_time = 0.0;
        result->message = "成功到达目标点";

        if (!face_client_->wait_for_service(chrono::seconds(2))) {
            RCLCPP_WARN(this->get_logger(), "视觉检测服务未上线，跳过检测");
            result->detect_number = -1;
            result->message = "成功到达目标点，但视觉检测服务未上线";
        } else {
            auto request = std::make_shared<FaceDetector::Request>();
            {
                lock_guard<mutex> lock(data_mutex_);
                if (last_image_) {
                    request->image = *last_image_;
                }
            }
            if (request->image.data.empty()) {
                RCLCPP_WARN(this->get_logger(), "没有收到相机图像，使用服务内置测试图");
            }
            auto future = face_client_->async_send_request(request);
            if (future.wait_for(chrono::seconds(10)) == future_status::ready) {
                auto response = future.get();
                result->detect_number = response->number;
                result->detect_use_time = response->use_time;
                result->message = "成功到达目标点并完成视觉检测";
                RCLCPP_INFO(
                    this->get_logger(), "视觉检测完成：数量=%d 耗时=%.3fs",
                    response->number, response->use_time);
            } else {
                RCLCPP_WARN(this->get_logger(), "视觉检测服务响应超时");
                result->detect_number = -1;
                result->message = "成功到达目标点，但视觉检测服务响应超时";
            }
        }

        result->result = Patrol::Result::SUCCESS;
        result->final_distance = static_cast<float>(distance);
        result->elapsed_time = static_cast<float>(
            chrono::duration<double>(chrono::steady_clock::now() - start_time).count());

        char state_buf[160];
        snprintf(
            state_buf, sizeof(state_buf),
            "SUCCESS 到达(%.2f,%.2f) 检测数量%d 耗时%.3fs",
            target_x, target_y, result->detect_number, result->detect_use_time);
        finish_with(state_buf, rclcpp_action::ResultCode::SUCCEEDED);
    }
};

int main(int argc, char * argv[])
{
    rclcpp::init(argc, argv);
    auto node = std::make_shared<PatrolActionServer>("patrol_action_server");
    rclcpp::executors::MultiThreadedExecutor executor;
    executor.add_node(node);
    executor.spin();
    rclcpp::shutdown();
    return 0;
}
