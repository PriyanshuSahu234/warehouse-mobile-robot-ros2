#!/usr/bin/env python3

import rclpy

from rclpy.node import Node

from std_msgs.msg import Bool
from geometry_msgs.msg import Twist


class EmergencyStop(Node):

    def __init__(self):

        super().__init__('emergency_stop')

        self.estop_active = self.estop_active

        self.cmd_pub = self.create_publisher(   
            Twist,
            '/cmd_vel',
            10
        )

        self.create_subscription(
            Bool,
            '/emergency_stop',
            self.estop_callback,
            10
        )

        self.get_logger().info(
            'Emergency Stop Node Started'
        )

    def estop_callback(self, msg):

        self.stop_active = msg.data

        if self.stop_active:

            cmd = Twist()

            cmd.linear.x = 0.0
            cmd.linear.y = 0.0
            cmd.linear.z = 0.0

            cmd.angular.x = 0.0
            cmd.angular.y = 0.0
            cmd.angular.z = 0.0

            self.cmd_pub.publish(cmd)

            self.get_logger().error(
                'EMERGENCY STOP ACTIVATED'
            )

        else:

            self.get_logger().info(
                'Emergency Stop Released'
            )


def main(args=None):

    rclpy.init(args=args)

    node = EmergencyStop()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    node.destroy_node()

    rclpy.shutdown()


if __name__ == '__main__':
    main()