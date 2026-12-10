import rclpy
from rclpy.node import Node
from tf2_ros import StaticTransformBroadcaster
from geometry_msgs.msg import TransformStamped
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
        transform=TransformStamped()
        transform.header.stamp=self.get_clock().now().to_msg()
        transform.header.frame_id="base_link"
        transform.child_frame_id="camera_link"
        transform.transform.translation.x=0.5
        transform.transform.translation.y=0.3
        transform.transform.translation.z=0.6
        q=quaternion_from_euler(math.radians(180),0,0)
        transform.transform.rotation.x=q[0]
        transform.transform.rotation.y=q[1]
        transform.transform.rotation.z=q[2]
        transform.transform.rotation.w=q[3]
        self.static_.sendTransform(transform)
        self.get_logger().info(f"正在发布静态TF：{transform}")
        

def main():
    rclpy.init()
    node=Static("Static")
    rclpy.spin(node)
    rclpy.shutdown()