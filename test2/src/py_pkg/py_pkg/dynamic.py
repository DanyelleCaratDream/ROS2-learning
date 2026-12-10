import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster
from tf_transformations import quaternion_from_euler
import math

class Dynamic(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.dynamic_=TransformBroadcaster(self)
        self.timer_=self.create_timer(2,self.publish)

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
        tf.header.frame_id="child"
        tf.header.stamp=self.get_clock().now().to_msg()
        tf.child_frame_id="grandchild"
        tf.transform.translation.x=0.1
        tf.transform.translation.y=0.1
        tf.transform.translation.z=0.2
        e=quaternion_from_euler(0,0,0)
        tf.transform.rotation.x=e[0]
        tf.transform.rotation.y=e[1]
        tf.transform.rotation.z=e[2]
        tf.transform.rotation.w=e[3]
        self.dynamic_.sendTransform(tf)
        self.get_logger().info(f"正在发布正态TF：{tf}")

def main():
    rclpy.init()
    node=Dynamic("Dynamic")
    rclpy.spin(node)
    rclpy.shutdown()