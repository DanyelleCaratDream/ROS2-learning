import rclpy
from rclpy.node import Node
from tf2_ros import TransformBroadcaster
from geometry_msgs.msg import TransformStamped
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
        transform=TransformStamped()
        transform.header.stamp=self.get_clock().now().to_msg()
        transform.header.frame_id="camera_link"
        transform.child_frame_id="bottle_link"
        transform.transform.translation.x=0.2
        transform.transform.translation.y=0.3
        transform.transform.translation.z=0.5
        q=quaternion_from_euler(0,0,0)
        transform.transform.rotation.x=q[0]
        transform.transform.rotation.y=q[1]
        transform.transform.rotation.z=q[2]
        transform.transform.rotation.w=q[3]
        self.dynamic_.sendTransform(transform)
        self.get_logger().info(f"正在发布动态TF：{transform}")
        

def main():
    rclpy.init()
    node=Dynamic("Dynamic")
    rclpy.spin(node)
    rclpy.shutdown()