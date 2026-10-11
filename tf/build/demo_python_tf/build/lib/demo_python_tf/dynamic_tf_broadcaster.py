import rclpy
from rclpy.node import Node
from tf2_ros import TransformBroadcaster
from geometry_msgs.msg import TransformStamped
from tf_transformations import quaternion_from_euler
import math

class TFBroadcaster(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.broadcast_=TransformBroadcaster(self)
        self.timer_=self.create_timer(1,self.publish_tf)

    def publish_tf(self):
        transform=TransformStamped()
        transform.header.frame_id="camera_link"
        transform.child_frame_id="bottle_link"
        transform.transform.translation.x=0.2
        transform.transform.translation.y=0.3
        transform.transform.translation.z=0.5

        q=quaternion_from_euler(math.radians(180),0,0)
        transform.transform.rotation.x=q[0]
        transform.transform.rotation.y=q[1]
        transform.transform.rotation.z=q[2]
        transform.transform.rotation.w=q[3]

        self.broadcast_.sendTransform(transform)
        self.get_logger().info(f"发布动态TF：{transform}")

def main():
    rclpy.init()
    node=TFBroadcaster("TFBroadcaster")
    rclpy.spin(node)
    rclpy.shutdown()