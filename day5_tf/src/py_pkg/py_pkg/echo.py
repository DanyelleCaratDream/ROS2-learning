import rclpy
from rclpy.node import Node
from tf2_ros import TransformListener,Buffer
from geometry_msgs.msg import TransformStamped
from tf_transformations import euler_from_quaternion
import math

class Listener(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.buffer_=Buffer()
        self.listener_=TransformListener(self.buffer_,self)
        self.timer_=self.create_timer(1,self.get_msg)

    def get_msg(self):
        try:
            result=self.buffer_.lookup_transform("base_link","bottle_link",rclpy.time.Time(seconds=0),rclpy.time.Duration(seconds=5))
            transform=result.transform
            self.get_logger().info(f"平移：{transform.translation}")
            self.get_logger().info(f"旋转：{transform.rotation}")
            e=euler_from_quaternion([transform.rotation.x,transform.rotation.y,transform.rotation.z,transform.rotation.w])
            self.get_logger().info(f"旋转角度：{e}")
        except Exception as ex:
            self.get_logger().warn(f"失败原因：{ex}")
            
def main():
    rclpy.init()
    node=Listener("Listener")
    rclpy.spin(node)
    rclpy.shutdown()