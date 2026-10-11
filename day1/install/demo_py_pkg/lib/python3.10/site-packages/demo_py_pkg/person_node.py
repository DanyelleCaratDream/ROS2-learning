import rclpy
from rclpy.node import Node

class PersonNode(Node):
    def __init__(self,node_name:str,age:int,name:str):
        super().__init__(node_name)
        self.age = age
        self.name = name

    def get_info(self):
        self.get_logger().info(f'PersonNode has been started with name: {self.name} and age: {self.age}.')
        self.get_logger().warn('Spinning the PersonNode...')
    

def main():
    rclpy.init()
    node = PersonNode('person_node', 25, 'John Doe')
    node.get_info()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()