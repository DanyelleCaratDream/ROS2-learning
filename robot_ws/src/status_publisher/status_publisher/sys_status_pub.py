import rclpy
from rclpy.node import Node
from status_interfaces.msg import SystemStatus
from std_msgs.msg import String
import psutil
import platform

class SysStatusPub(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.robot_state_="IDLE 等待目标点"
        self.pub_=self.create_publisher(SystemStatus,'sys_status',10)
        self.robot_state_sub_=self.create_subscription(String,'robot_state',self.robot_state_callback,10)
        self.timer_=self.create_timer(1,self.callback)
    def robot_state_callback(self,msg):
        self.robot_state_=msg.data
    def callback(self):
        '''
        builtin_interfaces/Time stamp
        string host_name
        float32 cpu_percent
        float32 memory_percent
        float32 memory_total
        float32 memory_available
        float64 net_sent
        float64 net_recv
        string robot_state
        '''
        cpu_percent=psutil.cpu_percent()
        memory_info=psutil.virtual_memory()
        net_io_counters=psutil.net_io_counters()

        msg=SystemStatus()
        msg.stamp=self.get_clock().now().to_msg()
        msg.host_name=platform.node()
        msg.cpu_percent=cpu_percent
        msg.memory_percent=memory_info.percent
        msg.memory_total=memory_info.total/1024/1024
        msg.memory_available=memory_info.available/1024/1024
        msg.net_sent=net_io_counters.bytes_sent/1024/1024
        msg.net_recv=net_io_counters.bytes_recv/1024/1024
        msg.robot_state=self.robot_state_

        self.get_logger().info(f"正在发布：{msg}")
        self.pub_.publish(msg)


def main():
    rclpy.init()
    node=SysStatusPub("self_define_node")
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
