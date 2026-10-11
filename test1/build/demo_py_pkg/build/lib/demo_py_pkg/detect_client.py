import rclpy
from rclpy.node import Node
from chapt4_interfaces.srv import FaceDetector
import os
from ament_index_python.packages import get_package_share_directory
import cv2
from cv_bridge import CvBridge
import time

class DetectClient(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.path_=os.path.join(get_package_share_directory("demo_py_pkg"),"resource","6d.jpg")
        self.image=cv2.imread(self.path_)
        self.bridge_=CvBridge()
        self.client_=self.create_client(FaceDetector,"FaceDetector")
        self.get_logger().warn(f"{nodename}启动！")

    def send_request(self):
        while self.client_.wait_for_service(timeout_sec=3) is False:
            self.get_logger().info("倒是让服务端上线啊？")
        request=FaceDetector.Request()
        request.image=self.bridge_.cv2_to_imgmsg(self.image)
        future=self.client_.call_async(request)
        rclpy.spin_until_future_complete(self,future)

        def futureback(future):
            response=future.result()
            self.show_response(response)

        future.add_done_callback(futureback)

    def show_response(self,response):
        self.get_logger().info(f"有{response.number}个梦梦！用时{response.use_time}s")
        for i in range(response.number):
            top=response.top[i]
            right=response.right[i]
            bottom=response.bottom[i]
            left=response.left[i]
            cv2.rectangle(self.image,(left,top),(right,bottom),(50,225,50),3)
        cv2.imshow("我的梦梦们！",self.image)
        cv2.waitKey()


def main():
    rclpy.init()
    node=DetectClient("DetectClient")
    node.send_request()
    rclpy.spin(node)
    rclpy.shutdown()