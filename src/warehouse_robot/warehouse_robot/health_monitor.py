#!/usr/bin/env python3

import rclpy

from rclpy.node import Node

from sensor_msgs.msg import LaserScan

from warehouse_robot_msgs.msg import RobotHealth


class HealthMonitor(Node):

    def __init__(self):

        super().__init__('health_monitor')
        self.estop_active = False

        self.last_scan_time = self.get_clock().now()

        self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )

        self.health_pub = self.create_publisher(
            RobotHealth,
            '/robot_health',
            10
        )

        self.create_timer(
            1.0,
            self.check_health
        )

        self.get_logger().info(
            'Health Monitor Started'
        )

    def scan_callback(self, msg):

        self.last_scan_time = self.get_clock().now()

    def check_health(self):

        health = RobotHealth()

        scan_age = (
            self.get_clock().now()
            - self.last_scan_time
        ).nanoseconds / 1e9

        health.lidar_ok = scan_age < 2.0

        health.battery_ok = True

        # health.emergency_stop = False

        if self.estop_active:
            health.state = "EMERGENCY_STOP"

        elif health.lidar_ok:
            health.state = "HEALTHY"

        else:
            health.state = "LIDAR_FAILED"

        self.health_pub.publish(health)


def main(args=None):

    rclpy.init(args=args)

    node = HealthMonitor()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    node.destroy_node()

    rclpy.shutdown()


if __name__ == '__main__':
    main()