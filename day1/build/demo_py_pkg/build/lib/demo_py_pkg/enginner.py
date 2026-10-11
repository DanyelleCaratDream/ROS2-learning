import rclpy
from demo_py_pkg.person_node import PersonNode

class EngineerNode(PersonNode):
    def __init__(self,node_name:str,age:int,name:str,project:str):
        super().__init__(node_name, age, name)
        self.project = project
        self.get_logger().info('Engineer node has been started.')

    def work(self):
        self.get_logger().info(f'Engineer is working on the {self.project} project.')

def main():
    rclpy.init()
    engineer_node = EngineerNode('engineer_node', 30, 'Alice Smith', 'AI Development')
    engineer_node.get_info()
    print("————————————————")
    engineer_node.work()
    rclpy.spin(engineer_node)
    engineer_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()