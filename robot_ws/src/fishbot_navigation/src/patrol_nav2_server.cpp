#include <rclcpp/rclcpp.hpp>
#include <rclcpp_action/rclcpp_action.hpp>
#include <nav2_msgs/action/navigate_to_pose.hpp>
#include <chapt4_interfaces/action/patrol.hpp>
#include <chapt4_interfaces/srv/face_detector.hpp>
#include <geometry_msgs/msg/transform_stamped.hpp>
#include <nav_msgs/msg/odometry.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <std_msgs/msg/string.hpp>
#include <tf2_ros/buffer.h>
#include <tf2_ros/transform_listener.h>

#include <atomic>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdio>
#include <deque>
#include <future>
#include <memory>
#include <mutex>
#include <string>
#include <thread>

using namespace std;
using Patrol = chapt4_interfaces::action::Patrol;
using GoalHandlePatrol = rclcpp_action::ServerGoalHandle<Patrol>;
using NavigateToPose = nav2_msgs::action::NavigateToPose;
using GoalHandleNavigate = rclcpp_action::ClientGoalHandle<NavigateToPose>;
using FaceDetector = chapt4_interfaces::srv::FaceDetector;

class PatrolNav2Server : public rclcpp::Node
{
private:
    rclcpp_action::Server<Patrol>::SharedPtr action_server_;
    rclcpp_action::Client<NavigateToPose>::SharedPtr nav_client_;
    rclcpp::Client<FaceDetector>::SharedPtr face_client_;
    rclcpp::Publisher<std_msgs::msg::String>::SharedPtr robot_state_pub_;
    rclcpp::Subscription<sensor_msgs::msg::Image>::SharedPtr image_sub_;
    rclcpp::CallbackGroup::SharedPtr callback_group_;

    std::shared_ptr<tf2_ros::Buffer> tf_buffer_;
    std::shared_ptr<tf2_ros::TransformListener> tf_listener_;

    mutex data_mutex_;
    sensor_msgs::msg::Image::ConstSharedPtr last_image_;
    bool has_image_{false};
    chrono::steady_clock::time_point last_image_time_{};

    // 固定单工作线程串行执行目标，避免 detached 线程在节点退出时仍然访问 this。
    mutex queue_mutex_;
    condition_variable queue_cv_;
    deque<shared_ptr<GoalHandlePatrol>> goal_queue_;
    bool stop_worker_{false};
    thread worker_;

    // handle_goal 中通过原子交换占用，防止 Reentrant 回调组下两个目标同时通过检查。
    atomic<bool> active_goal_{false};

    double goal_tolerance_{0.2};
    double nav_xy_tolerance_{0.2};
    double timeout_{30.0};
    double world_limit_{5.0};
    double face_board_x_{1.25};
    double face_board_y_{0.0};
    double nav_ready_timeout_{10.0};
    double image_fresh_timeout_{1.0};

public:
    explicit PatrolNav2Server(const string & nodename) : Node(nodename)
    {
        this->declare_parameter("goal_tolerance", 0.2);
        this->declare_parameter("nav_xy_tolerance", 0.2);
        this->declare_parameter("timeout", 30.0);
        this->declare_parameter("world_limit", 5.0);
        this->declare_parameter("face_board_x", 1.25);
        this->declare_parameter("face_board_y", 0.0);
        this->declare_parameter("nav_ready_timeout", 10.0);
        this->declare_parameter("image_fresh_timeout", 1.0);
        this->get_parameter("goal_tolerance", goal_tolerance_);
        this->get_parameter("nav_xy_tolerance", nav_xy_tolerance_);
        this->get_parameter("timeout", timeout_);
        this->get_parameter("world_limit", world_limit_);
        this->get_parameter("face_board_x", face_board_x_);
        this->get_parameter("face_board_y", face_board_y_);
        this->get_parameter("nav_ready_timeout", nav_ready_timeout_);
        this->get_parameter("image_fresh_timeout", image_fresh_timeout_);

        callback_group_ = this->create_callback_group(rclcpp::CallbackGroupType::Reentrant);

        robot_state_pub_ = this->create_publisher<std_msgs::msg::String>("/robot_state", 10);

        tf_buffer_ = std::make_shared<tf2_ros::Buffer>(this->get_clock());
        tf_listener_ = std::make_shared<tf2_ros::TransformListener>(*tf_buffer_);

        rclcpp::SubscriptionOptions sub_options;
        sub_options.callback_group = callback_group_;
        image_sub_ = this->create_subscription<sensor_msgs::msg::Image>(
            "/camera/image_raw", rclcpp::SensorDataQoS(),
            bind(&PatrolNav2Server::on_image_received, this, placeholders::_1),
            sub_options);

        face_client_ = this->create_client<FaceDetector>(
            "FaceDetector", rmw_qos_profile_services_default, callback_group_);
        nav_client_ = rclcpp_action::create_client<NavigateToPose>(
            this, "/navigate_to_pose", callback_group_);

        action_server_ = rclcpp_action::create_server<Patrol>(
            this, "patrol",
            bind(&PatrolNav2Server::handle_goal, this, placeholders::_1, placeholders::_2),
            bind(&PatrolNav2Server::handle_cancel, this, placeholders::_1),
            bind(&PatrolNav2Server::handle_accepted, this, placeholders::_1),
            rcl_action_server_get_default_options(),
            callback_group_);

        worker_ = thread([this]() { this->worker_loop(); });

        publish_robot_state("IDLE 等待目标点");
        RCLCPP_INFO(this->get_logger(), "Nav2 巡逻调度服务端启动，等待目标点");
    }

    ~PatrolNav2Server() override
    {
        {
            lock_guard<mutex> lock(queue_mutex_);
            stop_worker_ = true;
        }
        queue_cv_.notify_all();
        if (worker_.joinable()) {
            worker_.join();
        }
    }

    void worker_loop()
    {
        while (true) {
            shared_ptr<GoalHandlePatrol> goal_handle;
            {
                unique_lock<mutex> lock(queue_mutex_);
                queue_cv_.wait(lock, [this]() {
                    return stop_worker_ || !goal_queue_.empty();
                });
                if (stop_worker_) {
                    return;
                }
                goal_handle = goal_queue_.front();
                goal_queue_.pop_front();
            }
            execute(goal_handle);
            // execute 内部所有返回路径（包括取消/超时等待 Nav2 终态）结束后才释放占用。
            active_goal_ = false;
        }
    }

    rclcpp_action::GoalResponse handle_goal(
        const rclcpp_action::GoalUUID & uuid,
        shared_ptr<const Patrol::Goal> goal)
    {
        (void)uuid;
        if (active_goal_.exchange(true)) {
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
        {
            lock_guard<mutex> lock(queue_mutex_);
            goal_queue_.push_back(goal_handle);
        }
        queue_cv_.notify_one();
    }

    void on_image_received(const sensor_msgs::msg::Image::SharedPtr image)
    {
        lock_guard<mutex> lock(data_mutex_);
        last_image_ = image;
        last_image_time_ = chrono::steady_clock::now();
        has_image_ = true;
    }

    void publish_robot_state(const string & state)
    {
        auto msg = std_msgs::msg::String();
        msg.data = state;
        robot_state_pub_->publish(msg);
    }

    bool lookup_pose(double & x, double & y, double & yaw)
    {
        try {
            auto tf = tf_buffer_->lookupTransform(
                "map", "base_footprint", tf2::TimePointZero);
            x = tf.transform.translation.x;
            y = tf.transform.translation.y;
            auto q = tf.transform.rotation;
            yaw = atan2(2.0 * (q.w * q.z + q.x * q.y),
                        1.0 - 2.0 * (q.y * q.y + q.z * q.z));
            return true;
        } catch (const tf2::TransformException & ex) {
            RCLCPP_WARN_THROTTLE(
                this->get_logger(), *this->get_clock(), 2000,
                "查询 map->base_footprint TF 失败：%s", ex.what());
            return false;
        }
    }

    void run_face_detection(
        const chrono::steady_clock::time_point & arrival_time,
        Patrol::Result::SharedPtr result)
    {
        result->detect_number = 0;
        result->detect_use_time = 0.0;
        result->message = "成功到达目标点";

        // 只接受到达之后收到且仍在新鲜度窗口内的图像，避免相机停更时复用旧帧。
        sensor_msgs::msg::Image::ConstSharedPtr image;
        auto fresh_duration = chrono::duration_cast<chrono::steady_clock::duration>(
            chrono::duration<double>(image_fresh_timeout_));
        auto wait_deadline = arrival_time + fresh_duration;
        while (rclcpp::ok()) {
            {
                lock_guard<mutex> lock(data_mutex_);
                auto now = chrono::steady_clock::now();
                if (has_image_ && last_image_time_ >= arrival_time &&
                    now - last_image_time_ <= fresh_duration &&
                    now <= wait_deadline)
                {
                    image = last_image_;
                    break;
                }
            }
            if (chrono::steady_clock::now() >= wait_deadline) {
                break;
            }
            this_thread::sleep_for(chrono::milliseconds(20));
        }
        if (!image) {
            RCLCPP_WARN(
                this->get_logger(),
                "到达后 %.2fs 内未收到新鲜相机图像，跳过视觉检测",
                image_fresh_timeout_);
            result->detect_number = -1;
            result->message = "成功到达目标点，但未获取到新鲜相机图像";
            return;
        }

        if (!face_client_->wait_for_service(chrono::seconds(2))) {
            RCLCPP_WARN(this->get_logger(), "视觉检测服务未上线，跳过检测");
            result->detect_number = -1;
            result->message = "成功到达目标点，但视觉检测服务未上线";
            return;
        }

        auto request = std::make_shared<FaceDetector::Request>();
        request->image = *image;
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

    void execute(const shared_ptr<GoalHandlePatrol> goal_handle)
    {
        auto goal = goal_handle->get_goal();
        auto result = std::make_shared<Patrol::Result>();

        double target_x = goal->target_x;
        double target_y = goal->target_y;
        double tolerance = goal->tolerance > 0.0f ? goal->tolerance : goal_tolerance_;
        double timeout = goal->timeout_sec > 0.0f ? goal->timeout_sec : timeout_;

        auto start_time = chrono::steady_clock::now();
        auto elapsed_now = [&start_time]() {
                return chrono::duration<double>(
                    chrono::steady_clock::now() - start_time).count();
            };

        auto finish_with = [&](const string & message,
            rclcpp_action::ResultCode action_code)
        {
            // 占用状态由 worker_loop 在 execute 完全返回后统一释放。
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
            finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
            return;
        }

        // Nav2 目标检查器使用固定容差（与 nav2_params.yaml 的 general_goal_checker 一致）。
        // 请求容差小于该值时无法保证到达精度，直接拒绝；大于时到点必满足请求。
        if (tolerance + 1e-4 < nav_xy_tolerance_) {
            result->result = Patrol::Result::INVALID_TARGET;
            result->final_distance = 0.0;
            result->elapsed_time = 0.0;
            result->detect_number = 0;
            result->detect_use_time = 0.0;
            char buf[160];
            snprintf(
                buf, sizeof(buf),
                "目标容差 %.2fm 小于 Nav2 固定容差 %.2fm，任务无效",
                tolerance, nav_xy_tolerance_);
            result->message = buf;
            finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
            return;
        }
        if (tolerance > nav_xy_tolerance_ + 1e-4) {
            RCLCPP_INFO(
                this->get_logger(),
                "请求容差 %.2fm 大于 Nav2 固定容差 %.2fm，将按固定容差到达（满足请求）",
                tolerance, nav_xy_tolerance_);
        }

        auto nav_deadline = chrono::steady_clock::now() +
            chrono::duration_cast<chrono::steady_clock::duration>(
            chrono::duration<double>(timeout));
        auto ready_deadline = chrono::steady_clock::now() +
            chrono::duration_cast<chrono::steady_clock::duration>(
            chrono::duration<double>(nav_ready_timeout_));
        bool nav_ready = false;
        while (rclcpp::ok()) {
            if (goal_handle->is_canceling()) {
                result->result = Patrol::Result::CANCELED;
                result->final_distance = 0.0;
                result->elapsed_time = static_cast<float>(elapsed_now());
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "目标已取消";
                finish_with(result->message, rclcpp_action::ResultCode::CANCELED);
                return;
            }
            auto now = chrono::steady_clock::now();
            if (now >= nav_deadline) {
                result->result = Patrol::Result::TIMEOUT;
                result->final_distance = 0.0;
                result->elapsed_time = static_cast<float>(elapsed_now());
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "导航超时：等待 Nav2 服务期间超时";
                finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
                return;
            }
            if (now >= ready_deadline) {
                break;
            }
            if (nav_client_->wait_for_action_server(chrono::milliseconds(100))) {
                nav_ready = true;
                break;
            }
        }
        if (!rclcpp::ok()) {
            return;
        }
        if (!nav_ready) {
            result->result = Patrol::Result::TIMEOUT;
            result->final_distance = 0.0;
            result->elapsed_time = static_cast<float>(elapsed_now());
            result->detect_number = 0;
            result->detect_use_time = 0.0;
            result->message = "Nav2 navigate_to_pose 服务未上线";
            finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
            return;
        }

        auto nav_goal = NavigateToPose::Goal();
        nav_goal.pose.header.frame_id = "map";
        nav_goal.pose.header.stamp = this->now();
        nav_goal.pose.pose.position.x = target_x;
        nav_goal.pose.pose.position.y = target_y;
        double goal_yaw = atan2(face_board_y_ - target_y, face_board_x_ - target_x);
        nav_goal.pose.pose.orientation.x = 0.0;
        nav_goal.pose.pose.orientation.y = 0.0;
        nav_goal.pose.pose.orientation.z = sin(goal_yaw / 2.0);
        nav_goal.pose.pose.orientation.w = cos(goal_yaw / 2.0);

        publish_robot_state("NAVIGATING 正在调用 Nav2 前往目标点");
        RCLCPP_INFO(
            this->get_logger(), "开始前往目标点：(%.2f, %.2f) 朝向=%.2f rad",
            target_x, target_y, goal_yaw);

        auto send_goal_options = rclcpp_action::Client<NavigateToPose>::SendGoalOptions();
        auto send_future = nav_client_->async_send_goal(nav_goal, send_goal_options);

        // 取消或超时发生在“等待 Nav2 接受目标”阶段时，有界等待接受结果；
        // 若已被接受则取消内部 NavigateToPose，并等待它进入终态后再释放占用，
        // 避免旧 Nav2 目标尚未停止时新目标与旧任务重叠。
        auto wait_nav_terminal = [&](const shared_ptr<GoalHandleNavigate> & handle) {
                auto result_future = nav_client_->async_get_result(handle);
                auto end = chrono::steady_clock::now() + chrono::seconds(10);
                while (rclcpp::ok() &&
                    result_future.wait_for(chrono::milliseconds(100)) != future_status::ready &&
                    chrono::steady_clock::now() < end)
                {
                }
                if (result_future.wait_for(chrono::milliseconds(0)) != future_status::ready) {
                    RCLCPP_WARN(
                        this->get_logger(),
                        "等待 Nav2 旧目标进入终态超时，继续等待后才释放任务占用");
                    while (rclcpp::ok() &&
                        result_future.wait_for(chrono::milliseconds(100)) != future_status::ready)
                    {
                    }
                }
            };
        auto cancel_if_accepted = [&](auto & fut) {
                if (fut.wait_for(chrono::seconds(2)) != future_status::ready) {
                    nav_client_->async_cancel_all_goals();
                    if (fut.wait_for(chrono::seconds(2)) != future_status::ready) {
                        RCLCPP_WARN(
                            this->get_logger(),
                            "无法确认 Nav2 是否已接受目标，已请求取消全部 NavigateToPose 目标");
                        return;
                    }
                }
                auto handle = fut.get();
                if (handle) {
                    auto cancel_future = nav_client_->async_cancel_goal(handle);
                    cancel_future.wait_for(chrono::seconds(2));
                    wait_nav_terminal(handle);
                }
            };

        // 等待 Nav2 接受目标
        while (rclcpp::ok()) {
            if (goal_handle->is_canceling()) {
                cancel_if_accepted(send_future);
                result->result = Patrol::Result::CANCELED;
                result->final_distance = 0.0;
                result->elapsed_time = static_cast<float>(elapsed_now());
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "目标已取消";
                finish_with(result->message, rclcpp_action::ResultCode::CANCELED);
                return;
            }
            if (chrono::steady_clock::now() >= nav_deadline) {
                cancel_if_accepted(send_future);
                result->result = Patrol::Result::TIMEOUT;
                result->final_distance = 0.0;
                result->elapsed_time = static_cast<float>(elapsed_now());
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "导航超时：Nav2 未接受目标";
                finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
                return;
            }
            if (send_future.wait_for(chrono::milliseconds(100)) == future_status::ready) {
                break;
            }
        }
        if (!rclcpp::ok()) {
            return;
        }

        auto nav_goal_handle = send_future.get();
        if (!nav_goal_handle) {
            result->result = Patrol::Result::TIMEOUT;
            result->final_distance = 0.0;
            result->elapsed_time = static_cast<float>(elapsed_now());
            result->detect_number = 0;
            result->detect_use_time = 0.0;
            result->message = "Nav2 拒绝了导航目标";
            finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
            return;
        }

        auto result_future = nav_client_->async_get_result(nav_goal_handle);

        // 取消/超时后等待 Nav2 终态；若 10s 内未结束则继续等待，
        // worker 在此期间保持 active_goal_，防止新旧目标重叠。
        auto cancel_nav_and_wait = [&]() {
                auto cancel_future = nav_client_->async_cancel_goal(nav_goal_handle);
                cancel_future.wait_for(chrono::seconds(2));
                auto end = chrono::steady_clock::now() + chrono::seconds(10);
                while (rclcpp::ok() &&
                    result_future.wait_for(chrono::milliseconds(100)) != future_status::ready &&
                    chrono::steady_clock::now() < end)
                {
                }
                if (result_future.wait_for(chrono::milliseconds(0)) != future_status::ready) {
                    RCLCPP_WARN(
                        this->get_logger(),
                        "等待 Nav2 旧目标进入终态超时，继续等待后才释放任务占用");
                    while (rclcpp::ok() &&
                        result_future.wait_for(chrono::milliseconds(100)) != future_status::ready)
                    {
                    }
                }
            };

        publish_robot_state("NAVIGATING 正在自主导航");
        auto last_feedback_time = chrono::steady_clock::now() - chrono::milliseconds(200);
        double distance = 0.0;
        double heading_error = 0.0;

        while (rclcpp::ok()) {
            double elapsed = elapsed_now();

            if (goal_handle->is_canceling()) {
                cancel_nav_and_wait();
                result->result = Patrol::Result::CANCELED;
                result->final_distance = static_cast<float>(distance);
                result->elapsed_time = static_cast<float>(elapsed);
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "目标已取消";
                finish_with(result->message, rclcpp_action::ResultCode::CANCELED);
                return;
            }

            if (elapsed > timeout) {
                cancel_nav_and_wait();
                result->result = Patrol::Result::TIMEOUT;
                result->final_distance = static_cast<float>(distance);
                result->elapsed_time = static_cast<float>(elapsed);
                result->detect_number = 0;
                result->detect_use_time = 0.0;
                result->message = "导航超时";
                finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
                return;
            }

            if (result_future.wait_for(chrono::milliseconds(0)) == future_status::ready) {
                break;
            }

            auto now = chrono::steady_clock::now();
            if (now - last_feedback_time >= chrono::milliseconds(100)) {
                double x, y, yaw;
                if (lookup_pose(x, y, yaw)) {
                    distance = hypot(target_x - x, target_y - y);
                    double desired_bearing = atan2(target_y - y, target_x - x);
                    heading_error = atan2(
                        sin(desired_bearing - yaw), cos(desired_bearing - yaw));
                    auto feedback = std::make_shared<Patrol::Feedback>();
                    feedback->current_x = static_cast<float>(x);
                    feedback->current_y = static_cast<float>(y);
                    feedback->remaining_distance = static_cast<float>(distance);
                    feedback->heading_error = static_cast<float>(heading_error);
                    goal_handle->publish_feedback(feedback);
                }
                last_feedback_time = now;
            }
            this_thread::sleep_for(chrono::milliseconds(50));
        }
        if (!rclcpp::ok()) {
            return;
        }

        auto wrapped_result = result_future.get();
        auto nav_code = wrapped_result.code;

        if (nav_code == rclcpp_action::ResultCode::CANCELED) {
            result->result = Patrol::Result::CANCELED;
            result->final_distance = static_cast<float>(distance);
            result->elapsed_time = static_cast<float>(elapsed_now());
            result->detect_number = 0;
            result->detect_use_time = 0.0;
            result->message = "Nav2 导航已取消";
            finish_with(result->message, rclcpp_action::ResultCode::CANCELED);
            return;
        }
        if (nav_code != rclcpp_action::ResultCode::SUCCEEDED) {
            result->result = Patrol::Result::TIMEOUT;
            result->final_distance = static_cast<float>(distance);
            result->elapsed_time = static_cast<float>(elapsed_now());
            result->detect_number = 0;
            result->detect_use_time = 0.0;
            result->message = "Nav2 导航失败（含阻塞/恢复耗尽）";
            finish_with(result->message, rclcpp_action::ResultCode::ABORTED);
            return;
        }

        result->final_distance = static_cast<float>(distance);
        auto arrival_time = chrono::steady_clock::now();
        publish_robot_state("DETECTING 到达目标点，正在视觉检测");
        RCLCPP_INFO(this->get_logger(), "到达目标点，开始视觉检测");

        run_face_detection(arrival_time, result);

        double final_x, final_y, final_yaw;
        if (lookup_pose(final_x, final_y, final_yaw)) {
            result->final_distance = static_cast<float>(
                hypot(target_x - final_x, target_y - final_y));
        }

        result->result = Patrol::Result::SUCCESS;
        result->elapsed_time = static_cast<float>(elapsed_now());

        char state_buf[200];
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
    auto node = std::make_shared<PatrolNav2Server>("patrol_nav2_server");
    rclcpp::executors::MultiThreadedExecutor executor;
    executor.add_node(node);
    executor.spin();
    rclcpp::shutdown();
    return 0;
}
