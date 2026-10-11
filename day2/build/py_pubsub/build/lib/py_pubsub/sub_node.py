import rclpy
from rclpy.node import Node
from queue import Queue
from example_interfaces.msg import String
import espeakng
import threading
import time


class NovelSubNode(Node):
    def __init__(self,node_name):
        super().__init__(node_name)
        self.get_logger().info(f"{node_name}，启动！")
        self.novel_text=Queue()
        subscriber=self.create_subscription(String,'novel_line',self.callback,8)
        speak_thread=threading.Thread(target=self.speak)
        speak_thread.start()

    def callback(self,msg):
        self.novel_text.put(msg.data)

    def speak(self):
        speaker=espeakng.Speaker()
        speaker.voice='zh'
        while rclpy.ok():
            if self.novel_text.qsize()>0:
                text=self.novel_text.get()
                self.get_logger().info(f"朗读：{text}")
                speaker.say(text)
                speaker.wait()
            else:
                time.sleep(2)


def main():
    rclpy.init()
    node=NovelSubNode('novel_sub')
    rclpy.spin(node)
    rclpy.shutdown()