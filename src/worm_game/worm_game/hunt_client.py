import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from worm_interfaces.action import Hunt
from worm_interfaces.msg import GameState


class HuntClient(Node):
    def __init__(self):
        super().__init__('hunt_client')
        self.declare_parameter('tolerance', 0.3)
        self.tolerance = self.get_parameter('tolerance').value

        self.client = ActionClient(self, Hunt, 'hunt')
        self.create_subscription(GameState, '/game_state', self.state_callback, 10)

        self.goal_handle = None
        self.current_goal = None
        self.get_logger().info('hunt_client ready')

    def state_callback(self, msg):
        if msg.game_over:
            self.cancel_current()
            return
        if msg.food_x == 0.0 and msg.food_y == 0.0:
            return
        goal = (msg.food_x, msg.food_y)
        if self.current_goal is not None:
            same_x = abs(goal[0] - self.current_goal[0]) < 0.01
            same_y = abs(goal[1] - self.current_goal[1]) < 0.01
            if same_x and same_y:
                return
        self.send_goal(goal)

    def send_goal(self, goal):
        if not self.client.server_is_ready():
            return
        goal_msg = Hunt.Goal()
        goal_msg.target_x = float(goal[0])
        goal_msg.target_y = float(goal[1])
        goal_msg.tolerance = float(self.tolerance)
        self.current_goal = goal
        future = self.client.send_goal_async(
            goal_msg, feedback_callback=self.feedback_callback)
        future.add_done_callback(self.goal_response_callback)
        self.get_logger().info(f'Hunting food at ({goal[0]:.2f}, {goal[1]:.2f})')

    def goal_response_callback(self, future):
        handle = future.result()
        if not handle.accepted:
            self.current_goal = None
            return
        self.goal_handle = handle
        handle.get_result_async().add_done_callback(self.result_callback)

    def feedback_callback(self, feedback_msg):
        pass

    def result_callback(self, future):
        reached = future.result().result.reached
        self.get_logger().info(f'Hunt finished, reached = {reached}')

    def cancel_current(self):
        if self.goal_handle is not None:
            self.goal_handle.cancel_goal_async()
            self.goal_handle = None
        self.current_goal = None


def main(args=None):
    rclpy.init(args=args)
    node = HuntClient()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()