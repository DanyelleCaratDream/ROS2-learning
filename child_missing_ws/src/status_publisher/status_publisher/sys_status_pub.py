import rclpy
from rclpy.node import Node
from status_interfaces.msg import SystemStatus
import requests
from queue import Queue
import time

class StsStatusPub(Node):
    def __init__(self,nodename,second):
        super().__init__(nodename)
        self.queue_=Queue()
        self.pub_=self.create_publisher(SystemStatus,'sys_status',10)
        self.timer_=self.create_timer(second,self.callback)

    def download(self,url):
        resp=requests.get(url)
        resp.encoding=resp.apparent_encoding
        text=resp.text
        for line in text.splitlines():
            line_list=line.split(",")
            self.queue_.put(line_list)

    def callback(self):
        if self.queue_.qsize()>0:
            '''
            builtin_interfaces/Time stamp  # 显示时间戳
            string name  # 名字
            string teamname  # 团队名字
            string birthday  # 生日
            string star_sign  # 星座
            string sen  # 句子
            '''
            line=self.queue_.get()
            msg=SystemStatus()

            msg.stamp=self.get_clock().now().to_msg()
            msg.name=line[0]
            msg.teamname=line[1]
            msg.birthday=line[2]
            msg.star_sign=line[3]
            msg.sen=line[4]

            self.get_logger().info(f"正在发布：{msg}")
            self.pub_.publish(msg)
        else:
            self.get_logger().warn("耶没信息也！")


def main():
    rclpy.init()
    need_second=float(input("间隔秒数："))
    node=StsStatusPub("self_define_node",need_second)
    node.download("http://localhost:8000/idol.txt")
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
