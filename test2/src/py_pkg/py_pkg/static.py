import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from tf2_ros import StaticTransformBroadcaster
from tf_transformations import quaternion_from_euler
import math

class Static(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.static_=StaticTransformBroadcaster(self)
        self.publish()

    def publish(self):
        '''
        geometry_msgs/TransformStamped[] transforms
                #
                #
                std_msgs/Header header
                        builtin_interfaces/Time stamp
                                int32 sec
                                uint32 nanosec
                        string frame_id
                string child_frame_id
                Transform transform
                        Vector3 translation
                                float64 x
                                float64 y
                                float64 z
                        Quaternion rotation
                                float64 x 0
                                float64 y 0
                                float64 z 0
                                float64 w 1
        '''
        tf=TransformStamped()
        tf.header.frame_id="father"
        tf.header.stamp=self.get_clock().now().to_msg()
        tf.child_frame_id="child"
        tf.transform.translation.x=0.3
        tf.transform.translation.y=0.1
        tf.transform.translation.z=0.5
        e=quaternion_from_euler(math.radians(60),0,0)
        tf.transform.rotation.x=e[0]
        tf.transform.rotation.y=e[1]
        tf.transform.rotation.z=e[2]
        tf.transform.rotation.w=e[3]
        self.static_.sendTransform(tf)
        self.get_logger().info(f"正在发布静态TF：{tf}")

def main():
    rclpy.init()
    node=Static("Static")
    rclpy.spin(node)
    rclpy.shutdown()