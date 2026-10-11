import rclpy
from rclpy.node import Node

class Static(Node):
    def __init__(self,nodename):
        super().__init__(nodename)

def main():
    rclpy.init()
    node=Static("Static")
    rclpy.spin(node)
    rclpy.shutdown()