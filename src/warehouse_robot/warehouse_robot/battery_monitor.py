import rclpy
from rclpy.node import Node

from sensor_msgs.msg import BatteryState


class BatteryMonitor(Node):

    def __init__(self):
        super().__init__('battery_monitor')

        self.battery_percent = 100.0

        self.pub = self.create_publisher(
            BatteryState,
            '/battery_status',
            10
        )

        self.timer = self.create_timer(
            1.0,
            self.publish_battery
        )

    def publish_battery(self):

        msg = BatteryState()

        msg.percentage = self.battery_percent / 100.0

        self.pub.publish(msg)

        self.get_logger().info(
            f'Battery: {self.battery_percent:.1f}%'
        )

        self.battery_percent -= 1.0

        if self.battery_percent < 0:
            self.battery_percent = 100.0


def main(args=None):

    rclpy.init(args=args)

    node = BatteryMonitor()

    rclpy.spin(node)

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()