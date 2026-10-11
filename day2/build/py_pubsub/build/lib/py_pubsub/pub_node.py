import rclpy
from rclpy.node import Node
import requests
from queue import Queue
from example_interfaces.msg import String
import time

class NovelPubNode(Node):
    def __init__(self,node_name):
        super().__init__(node_name)
        self.get_logger().info(f"{node_name}，启动！")
        self.novel_text=Queue()
        self.publisher_=self.create_publisher(String,'novel_line',8)
        self.timer=self.create_timer(4,self.publish)

    def publish(self):
        if self.novel_text.qsize()>0:
            line=self.novel_text.get()
            msg=String()
            msg.data=line
            self.get_logger().warn(f"正在发布：{msg.data}")
            self.publisher_.publish(msg)
        else:
            self.get_logger().warn("耶没信息也！")
            time.sleep(2)

    def download(self,url):
        resp=requests.get(url)
        resp.encoding=resp.apparent_encoding
        text=resp.text
        for line in text.splitlines():
            self.novel_text.put(line)

def main():
    rclpy.init()
    node=NovelPubNode('novel_pub')
    node.download('http://localhost:8000/novel1.txt')
    rclpy.spin(node)
    rclpy.shutdown()