#!/usr/bin/env python3
"""在客户端启动前逐项检查 Nav2 巡逻链路所需接口是否就绪。"""
import argparse
import sys
import time

import rclpy
from rclpy.action import ActionClient
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from rclpy.utilities import remove_ros_args
from sensor_msgs.msg import Image
import tf2_ros

from chapt4_interfaces.action import Patrol
from chapt4_interfaces.srv import FaceDetector
from nav2_msgs.action import NavigateToPose

REQUIRED_TOPICS = ["/scan", "/odom", "/map", "/bumper_states", "/camera/image_raw"]
REQUIRED_TFS = [
    ("map", "odom"),
    ("odom", "base_footprint"),
    ("map", "base_footprint"),
]


class ReadinessChecker(Node):
    def __init__(self):
        super().__init__("nav2_readiness_checker")
        self.set_parameters([Parameter("use_sim_time", Parameter.Type.BOOL, True)])
        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, self)
        self.image_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
        )
        self.last_image_time = None
        self.create_subscription(
            Image, "/camera/image_raw", self.on_image, self.image_qos)
        self.face_client = self.create_client(FaceDetector, "/FaceDetector")
        self.patrol_client = ActionClient(self, Patrol, "/patrol")
        self.nav_client = ActionClient(self, NavigateToPose, "/navigate_to_pose")

    def on_image(self, _msg):
        self.last_image_time = time.monotonic()

    def missing_items(self):
        missing = []
        for topic in REQUIRED_TOPICS:
            if self.count_publishers(topic) == 0:
                missing.append(f"话题 {topic} 无发布者")

        now = self.get_clock().now()
        for target, source in REQUIRED_TFS:
            try:
                tf = self.tf_buffer.lookup_transform(
                    target, source, rclpy.time.Time(),
                    timeout=Duration(seconds=0.05))
                stamp = rclpy.time.Time.from_msg(tf.header.stamp)
                if now.nanoseconds > 0 and stamp.nanoseconds > 0:
                    age = (now - stamp).nanoseconds / 1e9
                    if age > 5.0:
                        missing.append(f"TF {target}->{source} 过旧（{age:.1f}s）")
            except Exception as exc:
                missing.append(f"TF {target}->{source} 不可用（{type(exc).__name__}）")

        if not self.face_client.wait_for_service(timeout_sec=0.05):
            missing.append("服务 /FaceDetector 未上线")
        if not self.patrol_client.wait_for_server(timeout_sec=0.05):
            missing.append("Action /patrol 未上线")
        if not self.nav_client.wait_for_server(timeout_sec=0.05):
            missing.append("Action /navigate_to_pose 未上线")

        if self.last_image_time is None:
            missing.append("尚未收到 /camera/image_raw 图像")
        elif time.monotonic() - self.last_image_time > 3.0:
            missing.append("/camera/image_raw 超过 3s 未更新")
        return missing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=90.0)
    args = parser.parse_args(remove_ros_args(args=sys.argv)[1:])

    rclpy.init()
    node = ReadinessChecker()
    deadline = time.monotonic() + args.timeout
    missing = []
    try:
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            missing = node.missing_items()
            if not missing:
                print(
                    "Nav2 接口就绪检查通过：话题 /scan /odom /map /bumper_states /camera/image_raw，"
                    "TF map->odom->base_footprint，服务 /FaceDetector，"
                    "Action /navigate_to_pose /patrol",
                    flush=True)
                return 0
        print(f"Nav2 接口就绪检查超时（{args.timeout:.0f}s），仍缺失：", file=sys.stderr)
        for item in missing:
            print(f"  - {item}", file=sys.stderr)
        return 1
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    sys.exit(main())
