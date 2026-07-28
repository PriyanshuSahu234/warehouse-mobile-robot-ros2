#!/usr/bin/env python3

import math
import time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.action.server import ServerGoalHandle
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float32, String
from std_srvs.srv import SetBool

# ── Custom action message (generated from DeliverItem.action) ───────────────
# If you have a proper package, import it like:
#   from my_robot_msgs.action import DeliverItem
# For this standalone demo we use the built-in NavigateToPose action as a
# stand-in, but the logic below mirrors a real DeliverItem action exactly.
# from nav2_msgs.action import NavigateToPose
from geometry_msgs.msg import PoseStamped
from warehouse_robot_msgs.action import DeliverItem
# ─────────────────────────────────────────────────────────────────────────────


class WarehouseRobot(Node):
    # ── Simulated delivery waypoints (x, y) in metres ───────────────────────
    LOCATIONS = {
        'shelf_A':    (2.0,  0.0),
        'shelf_B':    (4.0,  2.0),
        'shelf_C':    (4.0, -2.0),
        'charging':   (0.0,  0.0),
    }

    def __init__(self):
        super().__init__('warehouse_robot')

        # ── Parameters ───────────────────────────────────────────────────────
        self.declare_parameter('robot_speed',          0.5)
        self.declare_parameter('obstacle_threshold',   1.0)
        self.declare_parameter('drain_rate',           5.0)

        self.speed     = self.get_parameter('robot_speed').value
        self.threshold = self.get_parameter('obstacle_threshold').value
        self.drain     = self.get_parameter('drain_rate').value

        # ── State ─────────────────────────────────────────────────────────────
        self.state    = 'IDLE'
        self.battery  = 100.0
        self.obstacle = 999.0

        # Delivery action tracking
        self._active_goal:   ServerGoalHandle | None = None
        self._delivery_done: bool  = False
        self._target_name:   str   = ''
        self._dist_remaining: float = 0.0

        # ── Publishers ────────────────────────────────────────────────────────
        self.cmd_pub   = self.create_publisher(Twist,   '/cmd_vel',           10)
        self.state_pub = self.create_publisher(String,  '/robot_state',       10)
        self.bat_pub   = self.create_publisher(Float32, '/battery_level',     10)
        self.obs_pub   = self.create_publisher(Float32, '/obstacle_distance', 10)

        # ── Subscriptions ─────────────────────────────────────────────────────
        self.create_subscription(LaserScan, '/scan', self.scan_cb, 10)

        # ── Service  (/start_robot) ───────────────────────────────────────────
        self.create_service(SetBool, '/start_robot', self.start_cb)

        # ── Action Server  (/deliver_item) ────────────────────────────────────
        self._action_server = ActionServer(
            self,
            DeliverItem,          # message type (stand-in for DeliverItem)
            '/deliver_item',
            execute_callback  = self.execute_delivery,
            goal_callback     = self.goal_cb,
            cancel_callback   = self.cancel_cb,
        )

        # ── Timers ────────────────────────────────────────────────────────────
        self.create_timer(0.5, self.control_loop)
        self.create_timer(5.0, self.drain_battery)
        self.create_timer(2.0, self.print_dashboard)

        self.get_logger().info('Warehouse Robot Ready')
        self.get_logger().info('  Service : ros2 service call /start_robot std_srvs/srv/SetBool "{data: true}"')
        self.get_logger().info('  Action  : ros2 action send_goal /deliver_item warehouse_robot_msgs/action/DeliverItem "{target_location: shelf_A}" --feedback')

    # =========================================================================
    # SERVICE  –  Start / Stop
    # =========================================================================
    def start_cb(self, req, res):
        if req.data:
            if self.battery <= 10.0:
                res.success = False
                res.message = 'Battery too low – charge first!'
            elif self.state == 'LOW_BATTERY_STOP':
                res.success = False
                res.message = 'Robot in LOW_BATTERY_STOP. Cannot start.'
            else:
                self.state  = 'RUNNING'
                res.success = True
                res.message = 'Robot STARTED!'
        else:
            self.state  = 'IDLE'
            res.success = True
            res.message = 'Robot STOPPED!'
            self._cancel_active_goal('Robot stopped via service.')

        self.get_logger().info(f'[Service] → State: {self.state}  |  {res.message}')
        return res

    # =========================================================================
    # ACTION  –  Deliver Item
    # =========================================================================
    def goal_cb(self, goal_request):
        """Accept the goal only when the robot can move."""
        if self.state not in ('RUNNING', 'IDLE'):
            self.get_logger().warn('[Action] Goal REJECTED – robot not available.')
            return GoalResponse.REJECT
        self.get_logger().info('[Action] Goal ACCEPTED.')
        return GoalResponse.ACCEPT

    def cancel_cb(self, goal_handle):
        self.get_logger().info('[Action] Cancel requested.')
        return CancelResponse.ACCEPT

    def execute_delivery(self, goal_handle: ServerGoalHandle):
        """
        Simulated delivery: the robot 'drives' toward the target pose.
        Real distance is calculated from the goal pose; we count it down
        at robot_speed m/s with 0.5-second ticks.
        """
        self._active_goal = goal_handle

        # # Extract target position from the NavigateToPose goal
        # tx = goal_handle.request.pose.pose.position.x
        # ty = goal_handle.request.pose.pose.position.y
        # self._dist_remaining = math.hypot(tx, ty)

        # Find a friendly name for logging
        # self._target_name = self._location_name(tx, ty)

        # DeliverItem ka field use karo
        target = goal_handle.request.target_location
        self._target_name = target

        # LOCATIONS dict se coordinates lo
        if target in self.LOCATIONS:
            tx, ty = self.LOCATIONS[target]
            self._dist_remaining = math.hypot(tx, ty)
        else:
            self._dist_remaining = 5.0   # default distance
        self.get_logger().info(
            f'[Action] Delivery started → {self._target_name} '
            f'({self._dist_remaining:.2f} m away)'
        )

        if self.state == 'IDLE':
            self.state = 'RUNNING'

        feedback_msg = DeliverItem.Feedback()

        # ── Drive loop ────────────────────────────────────────────────────────
        while self._dist_remaining > 0.0:
            # Preemption checks
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                self.get_logger().info('[Action] Delivery CANCELLED.')
                self._active_goal = None
                result = DeliverItem.Result()
                return result

            if self.state in ('OBSTACLE_STOP', 'LOW_BATTERY_STOP', 'IDLE'):
                # Pause – keep waiting (obstacle may clear)
                self.get_logger().warn(
                    f'[Action] Delivery paused – robot state: {self.state}'
                )
                time.sleep(0.5)
                continue

            # Progress
            step = self.speed * 0.5           # distance covered per 0.5-s tick
            self._dist_remaining = max(0.0, self._dist_remaining - step)

            # Publish feedback
            feedback_msg.distance_remaining = self._dist_remaining
            goal_handle.publish_feedback(feedback_msg)

            self.get_logger().info(
                f'[Action] Feedback: {self._dist_remaining:.2f} m remaining …'
            )
            time.sleep(0.5)

        # ── Goal complete ─────────────────────────────────────────────────────
        if self.state not in ('LOW_BATTERY_STOP',):
            self.state = 'IDLE'

        goal_handle.succeed()
        self._active_goal = None

        result = DeliverItem.Result()
        self.get_logger().info(
            f'[Action] Delivery SUCCEEDED → arrived at {self._target_name}'
        )
        return result

    # =========================================================================
    # SUBSCRIPTION  –  Laser scan
    # =========================================================================
    def scan_cb(self, msg):
        valid = [r for r in msg.ranges if msg.range_min < r < msg.range_max]
        if not valid:
            return

        self.obstacle = min(valid)

        dist_msg      = Float32()
        dist_msg.data = float(self.obstacle)
        self.obs_pub.publish(dist_msg)

        if self.obstacle < self.threshold and self.state == 'RUNNING':
            self.state = 'OBSTACLE_STOP'
            self.get_logger().warn(
                f'Obstacle detected ({self.obstacle:.2f} m). Robot stopped.'
            )

        elif self.obstacle >= self.threshold and self.state == 'OBSTACLE_STOP':
            self.state = 'RUNNING'
            self.get_logger().info('Obstacle cleared. Robot resumed.')

    # =========================================================================
    # TIMER  –  Control loop (0.5 s)
    # =========================================================================
    def control_loop(self):
        cmd = Twist()

        if self.state == 'RUNNING':
            cmd.linear.x = float(self.speed)

        self.cmd_pub.publish(cmd)

        state_msg      = String()
        state_msg.data = self.state
        self.state_pub.publish(state_msg)

    # =========================================================================
    # TIMER  –  Battery drain (5 s)
    # =========================================================================
    def drain_battery(self):
        if self.state == 'RUNNING':
            self.battery = max(0.0, self.battery - self.drain)

            bat_msg      = Float32()
            bat_msg.data = float(self.battery)
            self.bat_pub.publish(bat_msg)

            if self.battery <= 10.0:
                self.state = 'LOW_BATTERY_STOP'
                self._cancel_active_goal('Battery critical.')
                self.get_logger().error(
                    f'Critical battery ({self.battery:.1f}%). Robot stopped.'
                )
            elif self.battery <= 30.0:
                self.get_logger().warn(f'Battery low ({self.battery:.1f}%)')
            else:
                self.get_logger().info(f'Battery: {self.battery:.1f}%')

    # =========================================================================
    # TIMER  –  Dashboard (2 s)
    # =========================================================================
    def print_dashboard(self):
        delivery = (
            f'{self._target_name} ({self._dist_remaining:.2f} m left)'
            if self._active_goal else '—'
        )
        print('\n╔══════════════════════════════╗')
        print('║      WAREHOUSE ROBOT HUD     ║')
        print('╠══════════════════════════════╣')
        print(f'║  State    : {self.state:<18}║')
        print(f'║  Battery  : {self.battery:<5.1f}%   ║')
        print(f'║  Obstacle : {self.obstacle:<6.2f} m ║')
        print(f'║  Speed    : {self.speed:<5.2f} m/s  ║')
        print(f'║  Delivery : {delivery:<18}║')
        print('╚══════════════════════════════╝')

    # =========================================================================
    # Helpers
    # =========================================================================
    def _cancel_active_goal(self, reason: str):
        if self._active_goal and not self._active_goal.is_cancel_requested:
            self._active_goal.canceled()
            self.get_logger().warn(f'[Action] Active delivery cancelled: {reason}')
            self._active_goal = None

    @staticmethod
    def _location_name(x: float, y: float) -> str:
        for name, (lx, ly) in WarehouseRobot.LOCATIONS.items():
            if abs(lx - x) < 0.1 and abs(ly - y) < 0.1:
                return name
        return f'({x:.1f}, {y:.1f})'


# =============================================================================
def main(args=None):
    rclpy.init(args=args)
    node = WarehouseRobot()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()