import rclpy
from rclpy.node import Node
from tf2_ros import TransformListener,Buffer
from geometry_msgs.msg import TransformStamped
from tf_transformations import euler_from_quaternion
import math

class TFListener(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.buffer_=Buffer()
        self.broadcast_=TransformListener(self.buffer_,self)
        self.timer_=self.create_timer(2,self.get_transform)

    def get_transform(self):
        try:
            result=self.buffer_.lookup_transform("base_link","bottle_link",rclpy.time.Time(seconds=0),rclpy.time.Duration(seconds=1))
            transform=result.transform
            self.get_logger().info(f"平移：{transform.translation}")
            self.get_logger().info(f"旋转：{transform.rotation}")
            rotation_euler=euler_from_quaternion([transform.rotation.x,transform.rotation.y,transform.rotation.z,transform.rotation.w])
            self.get_logger().info(f"旋转RPY：{rotation_euler}")
            
        except Exception as e:
            self.get_logger().warn(f"获取坐标失败，原因：{e}")

def main():
    rclpy.init()
    node=TFListener("TFListener")
    rclpy.spin(node)
    rclpy.shutdown()