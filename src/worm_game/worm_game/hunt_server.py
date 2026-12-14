import math
import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from turtlesim.msg import Pose
from worm_interfaces.action import Hunt


class HuntServer(Node):
    def __init__(self):
        super().__init__('hunt_server')
        self.declare_parameter('linear_gain', 1.5)
        self.declare_parameter('angular_gain', 6.0)
        self.declare_parameter('max_speed', 3.0)
        self.linear_gain = self.get_parameter('linear_gain').value
        self.angular_gain = self.get_parameter('angular_gain').value
        self.max_speed = self.get_parameter('max_speed').value

        self.cb_group = ReentrantCallbackGroup()
        self.pose = None
        self.active = None

        self.create_subscription(
            Pose, '/turtle1/pose', self.pose_callback, 10,
            callback_group=self.cb_group)
        self.cmd_pub = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)

        self.server = ActionServer(
            self, Hunt, 'hunt',
            execute_callback=self.execute,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            callback_group=self.cb_group)
        self.get_logger().info('hunt_server ready')

    def pose_callback(self, msg):
        self.pose = msg

    def goal_callback(self, goal_request):
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle):
        return CancelResponse.ACCEPT

    def stop(self):
        self.cmd_pub.publish(Twist())

    def execute(self, goal_handle):
        self.active = goal_handle
        goal = goal_handle.request
        feedback = Hunt.Feedback()
        result = Hunt.Result()

        while rclpy.ok():
            if self.active is not goal_handle:
                goal_handle.abort()
                result.reached = False
                return result

            if goal_handle.is_cancel_requested:
                self.stop()
                goal_handle.canceled()
                result.reached = False
                return result

            if self.pose is None:
                time.sleep(0.05)
                continue

            dx = goal.target_x - self.pose.x
            dy = goal.target_y - self.pose.y
            dist = math.hypot(dx, dy)

            feedback.distance = float(dist)
            goal_handle.publish_feedback(feedback)

            if dist < goal.tolerance:
                self.stop()
                goal_handle.succeed()
                result.reached = True
                return result

            angle_to_target = math.atan2(dy, dx)
            err = math.atan2(
                math.sin(angle_to_target - self.pose.theta),
                math.cos(angle_to_target - self.pose.theta))

            cmd = Twist()
            cmd.angular.z = self.angular_gain * err
            speed = min(self.max_speed, self.linear_gain * dist)
            cmd.linear.x = speed * max(0.0, math.cos(err))
            self.cmd_pub.publish(cmd)
            time.sleep(0.05)

        goal_handle.abort()
        result.reached = False
        return result


def main(args=None):
    rclpy.init(args=args)
    node = HuntServer()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()