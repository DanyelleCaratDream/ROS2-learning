#!/usr/bin/env python3
"""Nav2 巡逻批量客户端：串行发送 10 个 Patrol Goal，统计指标写 CSV/summary。"""
import argparse
import csv
import os
import sys
import time

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node

from chapt4_interfaces.action import Patrol
from gazebo_msgs.msg import ContactsState

# 出生点 (0, 0, yaw=0)，全部位于隔断左侧巡逻区并对 face_board (1.25, 0) 有视线
TARGETS = [
    (-0.8, 0.0), (-0.8, 0.6), (-0.8, -0.6), (-0.3, 0.8), (-0.3, -0.8),
    (0.2, 0.6), (0.2, -0.6), (-0.4, 0.0), (0.4, 0.3), (0.4, -0.3),
]
TOLERANCE = 0.2
TIMEOUT = 30.0

RESULT_NAMES = {0: "INVALID_TARGET", 1: "SUCCESS", 2: "TIMEOUT", 3: "CANCELED"}


class BatchPatrolClient(Node):
    def __init__(self):
        super().__init__("batch_patrol_nav2")
        self.client = ActionClient(self, Patrol, "/patrol")
        self.collision_count = 0
        self.last_collision = 0.0
        self.collision_sub = self.create_subscription(
            ContactsState, "/bumper_states", self.on_bumper, 10)

    def on_bumper(self, msg):
        if not msg.states:
            return
        now = time.monotonic()
        if now - self.last_collision >= 1.0:
            self.collision_count += 1
            self.last_collision = now

    def send_goal(self, index, x, y):
        goal = Patrol.Goal()
        goal.target_x = float(x)
        goal.target_y = float(y)
        goal.tolerance = TOLERANCE
        goal.timeout_sec = TIMEOUT

        send_future = self.client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_future)
        goal_handle = send_future.result()
        if goal_handle is None or not goal_handle.accepted:
            return {
                "index": index, "target_x": x, "target_y": y,
                "result_code": -1, "success": 0, "final_distance": 0.0,
                "elapsed_time": 0.0, "task_time_excl_detect": 0.0, "detect_number": 0,
                "detect_use_time": 0.0, "message": "目标被拒绝",
            }

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        wrapped = result_future.result()
        r = wrapped.result
        elapsed = float(r.elapsed_time)
        detect_use = float(r.detect_use_time)
        # 只扣除视觉模型推理耗时；到达后等待新帧与视觉服务通信仍计入其中。
        excl_detect = max(elapsed - detect_use, 0.0) if detect_use >= 0 else elapsed
        return {
            "index": index, "target_x": x, "target_y": y,
            "result_code": int(r.result),
            "success": 1 if int(r.result) == 1 else 0,
            "final_distance": round(float(r.final_distance), 3),
            "elapsed_time": round(elapsed, 3),
            "task_time_excl_detect": round(excl_detect, 3),
            "detect_number": int(r.detect_number),
            "detect_use_time": round(detect_use, 3),
            "message": r.message,
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=".", help="CSV/summary 输出目录")
    args = parser.parse_args()

    rclpy.init()
    node = BatchPatrolClient()
    if not node.client.wait_for_server(timeout_sec=10.0):
        node.get_logger().error("等待 /patrol Action 服务超时")
        node.destroy_node()
        rclpy.try_shutdown()
        return 1

    records = []
    try:
        for i, (x, y) in enumerate(TARGETS, start=1):
            node.get_logger().info(f"批量任务 {i}/{len(TARGETS)}：目标点({x:.2f}, {y:.2f})")
            rec = node.send_goal(i, x, y)
            node.get_logger().info(
                f"任务{i}结果：{RESULT_NAMES.get(rec['result_code'], 'UNKNOWN')} "
                f"最终距离{rec['final_distance']:.3f}m 耗时{rec['elapsed_time']:.2f}s "
                f"检测{rec['detect_number']}")
            records.append(rec)
    except KeyboardInterrupt:
        pass
    finally:
        ok = sum(r["success"] for r in records)
        collisions = node.collision_count
        node.destroy_node()
        rclpy.try_shutdown()

    os.makedirs(args.output_dir, exist_ok=True)
    csv_path = os.path.join(args.output_dir, "batch_results.csv")
    columns = [
        "index", "target_x", "target_y", "result_code", "success",
        "final_distance", "elapsed_time", "task_time_excl_detect",
        "detect_number", "detect_use_time", "message",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)

    excl_times = [r["task_time_excl_detect"] for r in records if r["success"]]
    avg_excl = sum(excl_times) / len(excl_times) if excl_times else 0.0
    rate = 100.0 * ok / len(records) if records else 0.0
    summary = (
        f"批量结果：{ok}/{len(records)} 成功（{rate:.1f}%）\n"
        f"平均任务耗时（扣除视觉推理）：{avg_excl:.2f}s\n"
        f"碰撞次数：{collisions}（/bumper_states 去抖计数）\n"
        f"CSV：{csv_path}\n"
    )
    with open(os.path.join(args.output_dir, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(summary)
    print(summary, end="")
    return 0 if records and ok == len(records) == len(TARGETS) else 1


if __name__ == "__main__":
    sys.exit(main())
