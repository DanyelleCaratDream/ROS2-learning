#include <rclcpp/rclcpp.hpp>
#include <rclcpp_action/rclcpp_action.hpp>
#include <chapt4_interfaces/action/patrol.hpp>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <string>
#include <vector>
using namespace std;
using Patrol = chapt4_interfaces::action::Patrol;
using GoalHandle = rclcpp_action::ClientGoalHandle<Patrol>;

struct GoalRecord
{
    int index;
    double target_x;
    double target_y;
    int result_code;
    bool success;
    double final_distance;
    double elapsed_time;
    string message;
};

class PatrolActionClient : public rclcpp::Node
{
private:
    rclcpp_action::Client<Patrol>::SharedPtr client_;

public:
    PatrolActionClient(const string & nodename) : Node(nodename)
    {
        client_ = rclcpp_action::create_client<Patrol>(this, "patrol");
    }

    bool wait_for_server()
    {
        while (!client_->wait_for_action_server(chrono::seconds(1))) {
            if (!rclcpp::ok()) {
                RCLCPP_ERROR(this->get_logger(), "等待巡逻Action服务端时rclcpp退出");
                return false;
            }
            RCLCPP_INFO(this->get_logger(), "等待巡逻Action服务端上线中……");
        }
        return true;
    }

    static string result_name(int code)
    {
        switch (code) {
            case Patrol::Result::SUCCESS: return "SUCCESS";
            case Patrol::Result::TIMEOUT: return "TIMEOUT";
            case Patrol::Result::CANCELED: return "CANCELED";
            case Patrol::Result::INVALID_TARGET: return "INVALID_TARGET";
            default: return "REJECTED";
        }
    }

    GoalRecord send_goal(
        int index, double target_x, double target_y,
        double tolerance, double timeout_sec, bool verbose)
    {
        GoalRecord record;
        record.index = index;
        record.target_x = target_x;
        record.target_y = target_y;
        record.result_code = -1;
        record.success = false;
        record.final_distance = 0.0;
        record.elapsed_time = 0.0;
        record.message = "目标被拒绝";

        auto goal = Patrol::Goal();
        goal.target_x = static_cast<float>(target_x);
        goal.target_y = static_cast<float>(target_y);
        goal.tolerance = static_cast<float>(tolerance);
        goal.timeout_sec = static_cast<float>(timeout_sec);

        rclcpp_action::Client<Patrol>::SendGoalOptions options;
        options.feedback_callback = [this, verbose](
            GoalHandle::SharedPtr, const shared_ptr<const Patrol::Feedback> feedback)
        {
            if (verbose) {
                RCLCPP_INFO(
                    this->get_logger(),
                    "反馈：当前位置(%.2f, %.2f) 剩余距离%.2fm 航向误差%.2frad",
                    feedback->current_x, feedback->current_y,
                    feedback->remaining_distance, feedback->heading_error);
            }
        };

        auto goal_future = client_->async_send_goal(goal, options);
        if (rclcpp::spin_until_future_complete(shared_from_this(), goal_future) !=
            rclcpp::FutureReturnCode::SUCCESS)
        {
            record.message = "发送目标失败";
            return record;
        }

        auto goal_handle = goal_future.get();
        if (!goal_handle) {
            record.message = "目标被服务端拒绝";
            return record;
        }

        auto result_future = client_->async_get_result(goal_handle);
        if (rclcpp::spin_until_future_complete(shared_from_this(), result_future) !=
            rclcpp::FutureReturnCode::SUCCESS)
        {
            record.message = "等待结果失败";
            return record;
        }

        auto wrapped = result_future.get();
        auto result = wrapped.result;
        record.result_code = result->result;
        record.success = result->result == Patrol::Result::SUCCESS;
        record.final_distance = result->final_distance;
        record.elapsed_time = result->elapsed_time;
        record.message = result->message;

        if (verbose) {
            RCLCPP_INFO(
                this->get_logger(),
                "结果：%s 最终距离%.3fm 耗时%.2fs 检测数量%d 检测耗时%.3fs 说明：%s",
                result_name(record.result_code).c_str(),
                record.final_distance, record.elapsed_time,
                result->detect_number, result->detect_use_time,
                result->message.c_str());
        }
        return record;
    }
};

static string escape_csv(const string & text)
{
    string out = text;
    for (auto & c : out) {
        if (c == ',') {
            c = ' ';
        }
    }
    return out;
}

static void run_batch(shared_ptr<PatrolActionClient> node)
{
    const vector<pair<double, double>> targets = {
        {1.5, 0.0}, {1.2, 0.8}, {0.5, 1.0}, {0.0, 0.6}, {0.8, -0.5},
        {1.5, -0.8}, {0.3, -1.0}, {-0.5, -0.5}, {-0.5, 0.5}, {0.5, 0.0}
    };

    vector<GoalRecord> records;
    for (size_t i = 0; i < targets.size(); ++i) {
        RCLCPP_INFO(
            node->get_logger(), "批量任务 %ld/%ld：目标点(%.2f, %.2f)",
            static_cast<long>(i + 1), static_cast<long>(targets.size()),
            targets[i].first, targets[i].second);
        auto record = node->send_goal(
            static_cast<int>(i + 1), targets[i].first, targets[i].second,
            0.2, 30.0, false);
        RCLCPP_INFO(
            node->get_logger(), "任务%ld结果：%s 最终距离%.3fm 耗时%.2fs",
            static_cast<long>(i + 1), PatrolActionClient::result_name(record.result_code).c_str(),
            record.final_distance, record.elapsed_time);
        records.push_back(record);
    }

    int success_count = 0;
    double success_distance_sum = 0.0;
    double success_distance_max = 0.0;
    double success_time_sum = 0.0;
    for (const auto & record : records) {
        if (record.success) {
            success_count++;
            success_distance_sum += record.final_distance;
            success_distance_max = max(success_distance_max, record.final_distance);
            success_time_sum += record.elapsed_time;
        }
    }

    filesystem::create_directories("results");
    ofstream csv("results/batch_results.csv");
    csv << "index,target_x,target_y,result_code,success,final_distance,elapsed_time,message\n";
    csv << fixed << setprecision(4);
    for (const auto & record : records) {
        csv << record.index << "," << record.target_x << "," << record.target_y << ","
            << record.result_code << "," << (record.success ? 1 : 0) << ","
            << record.final_distance << "," << record.elapsed_time << ","
            << escape_csv(record.message) << "\n";
    }
    csv.close();

    double success_rate = 100.0 * success_count / records.size();
    RCLCPP_INFO(node->get_logger(), "========== 批量任务汇总 ==========");
    RCLCPP_INFO(
        node->get_logger(), "总任务数：%ld，成功：%d，成功率：%.1f%%",
        static_cast<long>(records.size()), success_count, success_rate);
    if (success_count > 0) {
        RCLCPP_INFO(
            node->get_logger(),
            "成功任务平均最终误差：%.4fm，最大最终误差：%.4fm，平均耗时：%.2fs",
            success_distance_sum / success_count, success_distance_max,
            success_time_sum / success_count);
    }
    for (const auto & record : records) {
        if (!record.success) {
            RCLCPP_WARN(
                node->get_logger(), "失败任务%ld：%s %s",
                static_cast<long>(record.index),
                PatrolActionClient::result_name(record.result_code).c_str(),
                record.message.c_str());
        }
    }
    RCLCPP_INFO(node->get_logger(), "结果已写入：results/batch_results.csv");
}

int main(int argc, char * argv[])
{
    rclcpp::init(argc, argv);
    auto node = std::make_shared<PatrolActionClient>("patrol_action_client");

    if (!node->wait_for_server()) {
        rclcpp::shutdown();
        return 1;
    }

    if (argc >= 2 && string(argv[1]) == "--batch") {
        run_batch(node);
    } else {
        double target_x = argc >= 2 ? atof(argv[1]) : 1.5;
        double target_y = argc >= 3 ? atof(argv[2]) : 0.0;
        double tolerance = argc >= 4 ? atof(argv[3]) : 0.2;
        double timeout_sec = argc >= 5 ? atof(argv[4]) : 30.0;
        RCLCPP_INFO(
            node->get_logger(), "单点任务：目标(%.2f, %.2f) 容差%.2f 超时%.1f",
            target_x, target_y, tolerance, timeout_sec);
        node->send_goal(1, target_x, target_y, tolerance, timeout_sec, true);
    }

    rclcpp::shutdown();
    return 0;
}
