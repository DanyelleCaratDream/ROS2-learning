import rclpy
from rclpy.node import Node

def main():
    rclpy.init()
    node = Node('my_node')
    node.get_logger().info('Node has been started.')
    node.get_logger().warn('Spinning the node...')
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
