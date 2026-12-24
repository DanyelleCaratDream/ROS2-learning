#!/usr/bin/env python3
"""障碍实验：A 部分阻塞触发代价地图更新与重规划；B 完全阻塞触发恢复行为并移障重试。"""
import argparse
import csv
import math
import os
import time

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy

from chapt4_interfaces.action import Patrol
from gazebo_msgs.msg import ContactsState
from gazebo_msgs.srv import DeleteEntity, SpawnEntity
from nav2_msgs.msg import BehaviorTreeLog
from nav_msgs.msg import OccupancyGrid, Path


def now_s():
    return time.monotonic()


class ObstacleTestRunner(Node):
    def __init__(self, model_path):
        super().__init__("obstacle_test_runner")
        self.model_xml = open(model_path, encoding="utf-8").read()
        self.client = ActionClient(self, Patrol, "/patrol")
        self.spawn_cli = self.create_client(SpawnEntity, "/spawn_entity")
        self.delete_cli = self.create_client(DeleteEntity, "/delete_entity")

        self.collision_times = []
        self.last_collision = 0.0
        self.create_subscription(ContactsState, "/bumper_states", self.on_bumper, 10)

        self.costmap = None
        costmap_qos = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        self.create_subscription(
            OccupancyGrid, "/global_costmap/costmap", self.on_costmap, costmap_qos)
        self.create_subscription(Path, "/plan", self.on_plan, 10)
        self.create_subscription(
            BehaviorTreeLog, "/behavior_tree_log", self.on_bt_log, 10)

        self.plans = []          # (time, min_dist_to_obstacle, fingerprint)
        self.last_plan_fingerprint = None
        self.obstacle_xy = None
        self.costmap_marked_time = None
        self.pre_obstacle_fingerprint = None
        self.recovery_events = []  # (time, node_name, status)
        self.last_feedback = None
        self.feedback_cb = None
        self.feedback_count = 0

    # ---------- callbacks ----------
    def on_bumper(self, msg):
        if not msg.states:
            return
        t = now_s()
        if t - self.last_collision >= 1.0:
            self.collision_times.append(t)
            self.last_collision = t

    def on_costmap(self, msg):
        self.costmap = msg
        if self.obstacle_xy is not None and self.costmap_marked_time is None:
            if self.costmap_marked_at(*self.obstacle_xy):
                self.costmap_marked_time = now_s()

    @staticmethod
    def plan_fingerprint(msg):
        return tuple(
            (round(p.pose.position.x, 2), round(p.pose.position.y, 2))
            for p in msg.poses
        )

    def on_plan(self, msg):
        fingerprint = self.plan_fingerprint(msg)
        self.last_plan_fingerprint = fingerprint
        if self.obstacle_xy is None:
            return
        ox, oy = self.obstacle_xy
        min_d = min(
            (math.hypot(p.pose.position.x - ox, p.pose.position.y - oy)
             for p in msg.poses),
            default=float("inf"),
        )
        self.plans.append((now_s(), min_d, fingerprint))

    def on_bt_log(self, msg):
        for ev in msg.event_log:
            name = ev.node_name
            if any(k in name for k in ("Spin", "Backup", "Wait", "Clear", "Recovery")):
                if ev.current_status == "RUNNING":
                    self.recovery_events.append((now_s(), name, ev.current_status))

    def on_feedback(self, feedback_msg):
        self.last_feedback = feedback_msg.feedback
        self.feedback_count += 1

    # ---------- helpers ----------
    def collision_count(self):
        return len(self.collision_times)

    def spin_for(self, seconds):
        end = now_s() + seconds
        while rclpy.ok() and now_s() < end:
            rclpy.spin_once(self, timeout_sec=0.05)

    def spawn_obstacle(self, x, y):
        if not self.spawn_cli.wait_for_service(timeout_sec=10.0):
            raise RuntimeError("/spawn_entity 服务不可用")
        req = SpawnEntity.Request()
        req.name = "nav2_obstacle"
        req.xml = self.model_xml
        req.robot_namespace = ""
        req.reference_frame = "world"
        req.initial_pose.position.x = float(x)
        req.initial_pose.position.y = float(y)
        req.initial_pose.position.z = 0.2
        req.initial_pose.orientation.w = 1.0
        fut = self.spawn_cli.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=10.0)
        res = fut.result()
        if res is None or not res.success:
            raise RuntimeError(f"生成障碍失败：{None if res is None else res.status_message}")
        self.pre_obstacle_fingerprint = self.last_plan_fingerprint
        self.obstacle_xy = (float(x), float(y))
        self.plans.clear()
        self.costmap_marked_time = None
        self.get_logger().info(f"已生成障碍 at ({x:.2f}, {y:.2f})")

    def delete_obstacle(self):
        if not self.delete_cli.wait_for_service(timeout_sec=10.0):
            raise RuntimeError("/delete_entity 服务不可用")
        req = DeleteEntity.Request()
        req.name = "nav2_obstacle"
        fut = self.delete_cli.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=10.0)
        res = fut.result()
        if res is None or not res.success:
            raise RuntimeError(f"删除障碍失败：{None if res is None else res.status_message}")
        self.get_logger().info("已删除障碍")
        self.obstacle_xy = None

    def costmap_marked_at(self, x, y):
        if self.costmap is None:
            return False
        info = self.costmap.info
        col = int((x - info.origin.position.x) / info.resolution)
        row = int((y - info.origin.position.y) / info.resolution)
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                r, c = row + dr, col + dc
                if 0 <= r < info.height and 0 <= c < info.width:
                    if self.costmap.data[r * info.width + c] >= 90:
                        return True
        return False

    def send_goal(self, x, y, timeout_sec=30.0, max_wait=None, feedback_cb=None):
        goal = Patrol.Goal()
        goal.target_x = float(x)
        goal.target_y = float(y)
        goal.tolerance = 0.2
        goal.timeout_sec = float(timeout_sec)
        self.last_feedback = None
        self.feedback_cb = feedback_cb

        send_future = self.client.send_goal_async(goal, feedback_callback=self.on_feedback)
        rclpy.spin_until_future_complete(self, send_future, timeout_sec=10.0)
        goal_handle = send_future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.feedback_cb = None
            return {"accepted": False, "result_code": -1, "elapsed": 0.0,
                    "detect_number": 0, "message": "目标被拒绝"}
        result_future = goal_handle.get_result_async()
        wait_limit = max_wait if max_wait is not None else timeout_sec + 25.0
        end = now_s() + wait_limit
        last_seen = -1
        while rclpy.ok() and not result_future.done() and now_s() < end:
            rclpy.spin_once(self, timeout_sec=0.05)
            if feedback_cb is not None and self.feedback_count != last_seen \
                    and self.last_feedback is not None:
                last_seen = self.feedback_count
                feedback_cb(self.last_feedback)
        self.feedback_cb = None
        if not result_future.done():
            return {"accepted": True, "result_code": -9, "elapsed": now_s(),
                    "detect_number": 0, "message": "客户端等待结果超时"}
        wrapped = result_future.result()
        r = wrapped.result
        return {
            "accepted": True,
            "result_code": int(r.result),
            "elapsed": float(r.elapsed_time),
            "detect_number": int(r.detect_number),
            "message": r.message,
        }

    def return_to_start(self):
        self.get_logger().info("返回起点 (-0.5, 0.0)")
        res = self.send_goal(-0.5, 0.0, timeout_sec=40.0)
        self.get_logger().info(f"返回起点结果：{res['result_code']} elapsed={res['elapsed']:.2f}")
        return res["result_code"] == 1


def run_scenario_a(node):
    node.get_logger().info("===== 场景 A：部分阻塞 -> 代价地图更新 + 重规划 =====")
    obstacle = (2.5, 1.05)
    spawned = {"done": False}

    def feedback_cb(fb):
        if spawned["done"]:
            return
        if fb.current_x > 0.6:
            try:
                node.spawn_obstacle(*obstacle)
                spawned["done"] = True
            except Exception as exc:
                node.get_logger().error(f"spawn 失败：{exc}")

    collisions_before = node.collision_count()
    res = node.send_goal(3.0, 0.8, timeout_sec=60.0, feedback_cb=feedback_cb)
    if not spawned["done"]:
        # 兜底：如果机器人一开始就在障碍阈值外，仍生成障碍验证
        try:
            node.spawn_obstacle(*obstacle)
            spawned["done"] = True
        except Exception as exc:
            node.get_logger().error(f"兜底 spawn 失败：{exc}")
    node.spin_for(1.0)
    costmap_marked = node.costmap_marked_at(*obstacle)
    # 重规划证据：障碍进入代价地图后，收到与障碍出现前指纹不同的新路径。
    mark_time = node.costmap_marked_time
    pre_fp = node.pre_obstacle_fingerprint
    post_plans = [
        p for p in node.plans
        if mark_time is not None and p[0] >= mark_time
    ] if costmap_marked else []
    changed_plans = [
        p for p in post_plans
        if pre_fp is not None and p[2] != pre_fp
    ]
    replan = bool(changed_plans)
    replan_min_dist = min(p[1] for p in changed_plans) if changed_plans else None
    replan_delay = (
        round(changed_plans[0][0] - mark_time, 3)
        if changed_plans and mark_time is not None else None
    )
    min_dists = [round(p[1], 2) for p in node.plans[::max(1, len(node.plans) // 5)]]
    node.get_logger().info(
        f"场景A：result={res['result_code']} 障碍已标记={costmap_marked} "
        f"障碍前路径指纹有效={pre_fp is not None} 代价地图更新后路径数={len(post_plans)} "
        f"不同路径数={len(changed_plans)} 新路径到障碍最小距离={replan_min_dist} "
        f"新路径相对标记延迟={replan_delay}s 历史最小距离样本={min_dists}")
    row = {
        "scenario": "A_replan", "obstacle_x": obstacle[0], "obstacle_y": obstacle[1],
        "first_attempt_result": res["result_code"],
        "first_attempt_completed": int(res["result_code"] == 1),
        "recovery_triggered": 0, "replan_observed": int(replan),
        "replan_min_dist": "" if replan_min_dist is None else round(replan_min_dist, 3),
        "replan_time_after_mark": "" if replan_delay is None else replan_delay,
        "retry_result": "", "success": 1 if res["result_code"] == 1 and costmap_marked else 0,
        "elapsed_time": round(res["elapsed"], 3),
        "collisions": node.collision_count() - collisions_before,
        "costmap_marked": int(costmap_marked),
    }
    try:
        node.delete_obstacle()
    except Exception as exc:
        node.get_logger().error(f"删除障碍失败：{exc}")
    node.spin_for(2.0)
    node.return_to_start()
    return row


def run_scenario_b_trial(node, trial):
    node.get_logger().info(f"===== 场景 B 第 {trial} 次：完全阻塞 -> 恢复行为 -> 移障重试 =====")
    doorway = (1.6, 0.8)
    node.spawn_obstacle(*doorway)
    node.spin_for(2.0)
    marked = node.costmap_marked_at(*doorway)
    node.recovery_events.clear()
    collisions_before = node.collision_count()
    t0 = now_s()
    first = node.send_goal(2.5, 0.8, timeout_sec=20.0, max_wait=45.0)
    recovery_triggered = any(t >= t0 for t, _, _ in node.recovery_events)
    recovery_names = sorted(set(name for t, name, _ in node.recovery_events if t >= t0))
    node.get_logger().info(
        f"场景B首次：result={first['result_code']} 恢复行为={recovery_triggered} {recovery_names}")
    node.delete_obstacle()
    node.spin_for(2.0)
    retry = node.send_goal(2.5, 0.8, timeout_sec=40.0, max_wait=65.0)
    node.get_logger().info(f"场景B移障重试：result={retry['result_code']}")
    row = {
        "scenario": f"B_block_trial{trial}",
        "obstacle_x": doorway[0], "obstacle_y": doorway[1],
        "first_attempt_result": first["result_code"],
        "first_attempt_completed": int(first["result_code"] == 1),
        "recovery_triggered": int(recovery_triggered),
        "replan_observed": 0,
        "replan_min_dist": "",
        "replan_time_after_mark": "",
        "retry_result": retry["result_code"],
        "success": 1 if retry["result_code"] == 1 else 0,
        "elapsed_time": round(first["elapsed"] + retry["elapsed"], 3),
        "collisions": node.collision_count() - collisions_before,
        "costmap_marked": int(marked),
    }
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=".")
    parser.add_argument(
        "--model-path",
        default=os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "models", "nav2_obstacle", "model.sdf"),
    )
    parser.add_argument("--block-trials", type=int, default=3)
    args = parser.parse_args()

    rclpy.init()
    node = ObstacleTestRunner(args.model_path)
    if not node.client.wait_for_server(timeout_sec=15.0):
        node.get_logger().error("等待 /patrol Action 超时")
        node.destroy_node()
        rclpy.try_shutdown()
        return 1
    if not node.spawn_cli.wait_for_service(timeout_sec=10.0) or \
       not node.delete_cli.wait_for_service(timeout_sec=10.0):
        node.get_logger().error("等待 Gazebo spawn/delete 服务超时")
        node.destroy_node()
        rclpy.try_shutdown()
        return 1

    rows = []
    try:
        rows.append(run_scenario_a(node))
        for trial in range(1, args.block_trials + 1):
            rows.append(run_scenario_b_trial(node, trial))
            if trial < args.block_trials:
                node.return_to_start()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            node.delete_obstacle()
        except Exception:
            pass
        node.destroy_node()
        rclpy.try_shutdown()

    os.makedirs(args.output_dir, exist_ok=True)
    csv_path = os.path.join(args.output_dir, "results.csv")
    columns = [
        "scenario", "obstacle_x", "obstacle_y", "first_attempt_result",
        "first_attempt_completed", "recovery_triggered", "replan_observed",
        "replan_min_dist", "replan_time_after_mark", "retry_result", "success",
        "elapsed_time", "collisions", "costmap_marked",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in columns})

    b_rows = [r for r in rows if r["scenario"].startswith("B_")]
    b_first_ok = sum(r.get("first_attempt_completed", 0) for r in b_rows)
    b_rec = sum(r["recovery_triggered"] for r in b_rows)
    b_ok = sum(r["success"] for r in b_rows)
    a_rows = [r for r in rows if r["scenario"].startswith("A_")]
    a_marked = sum(r["costmap_marked"] for r in a_rows)
    a_replan = sum(r["replan_observed"] for r in a_rows)
    a_done = sum(r["success"] for r in a_rows)
    summary = (
        f"场景A 障碍进入代价地图且到达成功：{a_done}/{len(a_rows)}\n"
        f"场景A 代价地图标记障碍：{a_marked}/{len(a_rows)}\n"
        f"场景A 可证明重规划（代价地图更新后出现不同路径）：{a_replan}/{len(a_rows)}\n"
        f"场景B 首次完全阻塞任务完成：{b_first_ok}/{len(b_rows)}（预期 0，未移障前应 TIMEOUT）\n"
        f"场景B 恢复行为触发：{b_rec}/{len(b_rows)}\n"
        f"场景B 移障后重新发目标成功：{b_ok}/{len(b_rows)}\n"
        f"总碰撞次数：{sum(r['collisions'] for r in rows)}\n"
        f"CSV：{csv_path}\n"
    )
    with open(os.path.join(args.output_dir, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(summary)
    print(summary, end="")
    return 0 if a_rows and all(r["success"] for r in a_rows) and b_ok == len(b_rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
