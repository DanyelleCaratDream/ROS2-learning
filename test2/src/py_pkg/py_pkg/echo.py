import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformListener,Buffer
from tf_transformations import euler_from_quaternion
import math

class Listener(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.buffer_=Buffer()
        self.listener_=TransformListener(self.buffer_,self)
        self.timer_=self.create_timer(1,self.receive)

    def receive(self):
        try:
            result=self.buffer_.lookup_transform("father","grandchild",rclpy.time.Time(seconds=0),rclpy.time.Duration(seconds=3))
            transform=result.transform
            self.get_logger().info(f"平移：{transform.translation}")
            self.get_logger().info(f"旋转（原）：{transform.rotation}")
            q=euler_from_quaternion([transform.rotation.x,transform.rotation.y,transform.rotation.z,transform.rotation.w])
            self.get_logger().info(f"旋转（转）：{q}")

        except Exception as e:
            self.get_logger().warn(f"出错，原因{e}")

def main():
    rclpy.init()
    node=Listener("Listener")
    rclpy.spin(node)
    rclpy.shutdown()