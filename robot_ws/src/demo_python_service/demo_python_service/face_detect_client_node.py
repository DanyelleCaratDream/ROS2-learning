import rclpy
from rclpy.node import Node
from chapt4_interfaces.srv import FaceDetector
import face_recognition 
import cv2
from ament_index_python.packages import get_package_share_directory
import os
from cv_bridge import CvBridge
import time
from rcl_interfaces.srv import SetParameters
from rcl_interfaces.msg import Parameter,ParameterValue,ParameterType

class FaceClientDetector(Node):
    def __init__(self,nodename):
        super().__init__(nodename)
        self.bridge=CvBridge()
        self.default_path=os.path.join(get_package_share_directory("demo_python_service"),"resource","5d.jpg")
        self.get_logger().warn("人脸识别客户端启动！")
        self.client=self.create_client(FaceDetector,"FaceDetector")
        self.image=cv2.imread(self.default_path)

    def call_set_parameters(self,parameters):
        update_param_client=self.create_client(SetParameters,"/FaceDetector/set_parameters")
        while update_param_client.wait_for_service(timeout_sec=2) is False:
            self.get_logger().info("等待服务端上线！")
        request=SetParameters.Request()
        request.parameters=parameters
        future=update_param_client.call_async(request)
        rclpy.spin_until_future_complete(self,future)
        response=future.result()
        return response

    def update_detect_node(self,model="hog"):
        param=Parameter()
        param.name="model"
        param_value=ParameterValue()
        param_value.string_value=model
        param_value.type=ParameterType.PARAMETER_STRING
        param.value=param_value
        response=self.call_set_parameters([param])
        for result in response.results:
            self.get_logger().info(f"设置参数结果：{result.successful} {result.reason}")

    def send_request(self):
        while self.client.wait_for_service(timeout_sec=1) is False:
            self.get_logger().info("等待服务端上线！")
        request=FaceDetector.Request()
        request.image=self.bridge.cv2_to_imgmsg(self.image)
        future=self.client.call_async(request)
        # rclpy.spin_until_future_complete(self, future)

        def result_callback(result_future):
            response=result_future.result()
            self.get_logger().info(f"接收到响应，共{response.number}张人脸，耗时{response.use_time}s")
            # self.show_response(response)
        future.add_done_callback(result_callback)


    def show_response(self,response):
        for i in range(response.number):
            top=response.top[i]
            right=response.right[i]
            bottom=response.bottom[i]
            left=response.left[i]
            cv2.rectangle(self.image,(left,top),(right,bottom),(125,235,125),3)
        cv2.imshow("Face Detect Result",self.image)
        cv2.waitKey(0)


def main():
    rclpy.init()
    node=FaceClientDetector("FaceClientDetector")
    node.update_detect_node('hog')
    node.send_request()
    node.update_detect_node('cnn')
    node.send_request()
    rclpy.spin(node)
    rclpy.shutdown()