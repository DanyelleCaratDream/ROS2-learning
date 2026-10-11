import rclpy
from rclpy.node import Node
from chapt4_interfaces.srv import FaceDetector
import os
from ament_index_python.packages import get_package_share_directory
import cv2
from cv_bridge import CvBridge
import face_recognition
import time

class DetectNode(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.path_=os.path.join(get_package_share_directory("demo_py_pkg"),"resource","6d.jpg")
        self.bridge_=CvBridge()
        self.declare_parameter("number_of_times_to_upsample",1)
        self.declare_parameter("model","hog")
        self.number_of_times_to_upsample=self.get_parameter("number_of_times_to_upsample").value
        self.model=self.get_parameter("model").value
        self.srv_=self.create_service(FaceDetector,"FaceDetector",self.callback)
        self.get_logger().warn(f"{nodename}启动！")

    def callback(self,request,response):
        if request.image.data:
            pic=self.bridge_.imgmsg_to_cv2(request.image)
        else:
            self.get_logger().warn("没图片欸？我自己搞默认图片啦")
            pic=cv2.imread(self.path_)

        start_time=time.time()
        face_locations=face_recognition.face_locations(pic,self.number_of_times_to_upsample,self.model)
        response.use_time=time.time()-start_time
        response.number=len(face_locations)
        for top,right,bottom,left in face_locations:
            response.top.append(top)
            response.right.append(right)
            response.bottom.append(bottom)
            response.left.append(left)
        return response

def main():
    rclpy.init()
    node=DetectNode("DetectNode")
    rclpy.spin(node)
    rclpy.shutdown()