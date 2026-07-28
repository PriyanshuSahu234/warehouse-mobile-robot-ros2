import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy

class SensorPublisher(Node):
    def __init__(self):
        super().__init__('sensor_publisher')

        qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=1,
            durability=DurabilityPolicy.VOLATILE
        )

        self.publisher_ = self.create_publisher(String, '/sensor_data', qos)
        self.timer = self.create_timer(0.1, self.publish_callback)  # 10Hz
        self.count = 0

    def publish_callback(self):
        msg = String()
        msg.data = f'Sensor reading: {self.count}'
        self.publisher_.publish(msg)
        self.get_logger().info(f'Published: {msg.data}')
        self.count += 1

def main():
    rclpy.init()
    node = SensorPublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()