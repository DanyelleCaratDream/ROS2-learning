#!/usr/bin/env python3
"""无头建图行驶脚本：用 /odom 闭环驱动机器人走完 nav2_room 两个区域。

只用于建图；导航运行态下不要启动本脚本。
"""
import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node

# 航点按机器人出生点 (0, 0, yaw=0) 规划；门洞位于 x=1.6, y∈[0.4, 1.2]
WAYPOINTS = [
    (-0.8, 0.0),    # 左侧巡逻区
    (-0.8, 0.8),
    (-0.3, 0.8),
    (2.8, 0.8),     # 穿门洞进入右侧房间
    (2.8, -1.2),    # 右侧房间上方/下方绕行
    (2.2, -1.2),
    (2.2, 1.2),
    (2.8, 1.2),
    (2.0, 0.8),
    (-0.3, 0.8),    # 穿门洞返回
    (-0.8, -1.2),
    (-0.3, -1.2),
    (0.7, -0.8),
    (0.7, 0.8),
    (0.0, 0.0),
]


def yaw_from_quat(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                      1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


class MappingDrive(Node):
    def __init__(self):
        super().__init__("mapping_drive")
        self.declare_parameter("speed_scale", 1.0)
        self.speed_scale = float(self.get_parameter("speed_scale").value)
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.sub = self.create_subscription(
            Odometry, "/odom", self.on_odom, 10)
        self.x = None
        self.y = None
        self.yaw = 0.0
        self.index = 0
        self.done = False
        self.timer = self.create_timer(0.05, self.tick)
        self.spin_end = None
        self.wait_start = time.monotonic()

    def on_odom(self, msg):
        self.x = msg.pose.pose.position.x
        self.y = msg.pose.pose.position.y
        self.yaw = yaw_from_quat(msg.pose.pose.orientation)

    def publish(self, linear_x, angular_z):
        msg = Twist()
        msg.linear.x = float(linear_x) * self.speed_scale
        msg.angular.z = float(angular_z) * self.speed_scale
        self.pub.publish(msg)

    def tick(self):
        if self.done:
            return
        if self.x is None:
            if time.monotonic() - self.wait_start > 15.0:
                self.get_logger().error("等待 /odom 超时")
                self.done = True
            return

        if self.spin_end is not None:
            if time.monotonic() < self.spin_end:
                self.publish(0.0, 0.8)
            else:
                self.publish(0.0, 0.0)
                self.get_logger().info("建图行驶完成")
                self.done = True
            return

        if self.index >= len(WAYPOINTS):
            self.publish(0.0, 0.0)
            self.spin_end = time.monotonic() + 8.0
            self.get_logger().info("航点走完，原地转一圈后结束")
            return

        gx, gy = WAYPOINTS[self.index]
        dx, dy = gx - self.x, gy - self.y
        dist = math.hypot(dx, dy)
        if dist < 0.12:
            self.get_logger().info(
                f"到达航点 {self.index + 1}/{len(WAYPOINTS)} ({gx:.2f}, {gy:.2f})")
            self.index += 1
            return

        desired_yaw = math.atan2(dy, dx)
        err = wrap(desired_yaw - self.yaw)
        if abs(err) > 0.18:
            self.publish(0.0, max(-0.8, min(0.8, 2.0 * err)))
        else:
            angular = max(-0.5, min(0.5, 1.5 * err))
            self.publish(0.25, angular)


def main():
    rclpy.init()
    node = MappingDrive()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)
        node.publish(0.0, 0.0)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
