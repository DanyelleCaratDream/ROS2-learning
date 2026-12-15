import rclpy
from rclpy.node import Node
from chapt4_interfaces.srv import FaceDetector
import face_recognition 
import cv2
from ament_index_python.packages import get_package_share_directory
import os
from cv_bridge import CvBridge
import time
from rcl_interfaces.msg import SetParametersResult

class FaceDetectorNode(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.bridge=CvBridge()
        self.default_path=os.path.join(get_package_share_directory("demo_python_service"),"resource","5d.jpg")
        self.declare_parameter("number_of_times_to_upsample",1)
        self.declare_parameter("model","hog")
        self.number_of_times_to_upsample=self.get_parameter("number_of_times_to_upsample").value
        self.model=self.get_parameter("model").value
        self.service_=self.create_service(FaceDetector,'FaceDetector',self.detect_face_callback)
        self.add_on_set_parameters_callback(self.parameters_callback)
        print("人脸识别启动！")

    def parameters_callback(self,parameters):
        for parameter in parameters:
            self.get_logger().info(f"{parameter.name}->{parameter.value}")
            if parameter.name=="number_of_times_to_upsample":
                self.number_of_times_to_upsample=parameter.value
            if parameter.name=="model":
                self.model=parameter.value
        return SetParametersResult(successful=True)

    def detect_face_callback(self,request,response):
        if request.image.data:
            cv_image=self.bridge.imgmsg_to_cv2(request.image)
        else:
            self.get_logger().info("没有图像，我自己搞默认图像了哈")
            cv_image=cv2.imread(self.default_path)

        start_time=time.time()
        self.get_logger().info("正在识别……")
        face_locations=face_recognition.face_locations(cv_image,number_of_times_to_upsample=self.number_of_times_to_upsample,model=self.model)
        response.use_time=time.time()-start_time
        response.number=len(face_locations)
        for top,right,bottom,left in face_locations:
            response.top.append(top)
            response.right.append(right)
            response.bottom.append(bottom)
            response.left.append(left)
            response.classes.append("face")
        return response
        

def main():
    rclpy.init()
    node=FaceDetectorNode("FaceDetector")
    rclpy.spin(node)
    rclpy.shutdown()