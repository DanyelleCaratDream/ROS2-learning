from demo_py_pkg.person_node import PersonNode
import rclpy
from rclpy.node import Node

class writer(PersonNode):
    def __init__(self,node_name:str,age:int,name:str,book:str):
        super().__init__(node_name,age,name)
        self.book = book

    def write_book(self):
        self.get_logger().info(f'WriterNode has been started with name: {self.name}, age: {self.age}, and book: {self.book}.')
        self.get_logger().warn('Spinning the WriterNode...')

def main():
    rclpy.init()
    node = writer('writer_node', 30, 'Jane Smith', 'The Great Novel')
    node.write_book()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()