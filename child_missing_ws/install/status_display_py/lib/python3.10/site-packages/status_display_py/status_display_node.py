import sys
import threading
from queue import Queue, Empty

import espeakng
import rclpy
from rclpy.node import Node
from status_interfaces.msg import SystemStatus
from PyQt5.QtWidgets import QApplication, QLabel
from PyQt5.QtCore import QObject, QTimer, pyqtSignal


class TextBridge(QObject):
    """跨线程传文字用：worker 线程 emit，Qt 自动排队回主线程执行"""
    text_ready = pyqtSignal(str)


class SysStatusDisplay(Node):
    def __init__(self):
        super().__init__("sys_status_display")
        self.label_ = QLabel()
        self.sub_ = self.create_subscription(
            SystemStatus, "sys_status", self.on_msg, 10)
        self.label_.setText(self.fmt(SystemStatus()))   # 收到第一条消息前的占位
        self.label_.show()

        # 念和显示都排在同一个线程里，一条一条串着做
        self.text_bridge_ = TextBridge()
        self.text_bridge_.text_ready.connect(self.label_.setText)
        self.msg_queue_ = Queue()
        self.speak_thread_ = threading.Thread(
            target=self.speak_loop, daemon=True)
        self.speak_thread_.start()

    def on_msg(self, msg):
        # 回调里什么都不做，整个消息丢进队列立刻返回，绝不阻塞
        self.msg_queue_.put(msg)

    def speak_loop(self):
        """独立线程：念完当前的，再把界面刷成当前的，然后才轮下一条"""
        speaker = espeakng.Speaker()
        speaker.voice = "zh"
        while rclpy.ok():
            try:
                msg = self.msg_queue_.get(timeout=0.5)
            except Empty:
                continue
            if msg.sen:
                speaker.say(msg.sen)
            self.text_bridge_.text_ready.emit(self.fmt(msg))    # 2. 再显示
            speaker.wait()                                  # 1. 先念完


    def fmt(self, msg):
        return (f"==========我的宝贝们亮个相吧！！！==========\n"
                f"时间戳:\t{msg.stamp.sec}\n"
                f"名字:\t{msg.name}\n"
                f"团队名字:\t{msg.teamname}\n"
                f"生日:\t{msg.birthday}\n"
                f"星座:\t{msg.star_sign}\n"
                f"================================")


def main():
    rclpy.init()
    app = QApplication(sys.argv)
    node = SysStatusDisplay()

    # 把 ROS 的处理切碎，挂到 Qt 的事件循环上——全程只在主线程，不用开线程
    timer = QTimer()
    timer.timeout.connect(lambda: rclpy.spin_once(node, timeout_sec=0))
    timer.start(50)

    try:
        app.exec_()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
