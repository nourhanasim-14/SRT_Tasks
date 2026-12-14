import math
import random

import rclpy
from rclpy.node import Node
from std_srvs.srv import Empty
from turtlesim.msg import Pose
from turtlesim.srv import Kill, Spawn, TeleportAbsolute
from worm_interfaces.msg import GameState


class GameManager(Node):
    def __init__(self):
        super().__init__('game_manager')

        self.declare_parameter('eating_distance', 0.6)
        self.declare_parameter('wall_margin', 0.4)
        self.declare_parameter('world_size', 11.0)
        self.declare_parameter('tail_spacing', 8)
        self.declare_parameter('self_hit_distance', 0.35)

        self.eating_distance = self.get_parameter('eating_distance').value
        self.wall_margin = self.get_parameter('wall_margin').value
        self.world_size = self.get_parameter('world_size').value
        self.spacing = int(self.get_parameter('tail_spacing').value)
        self.self_hit_distance = self.get_parameter('self_hit_distance').value

        self.head = None
        self.score = 0
        self.length = 0
        self.game_over = False
        self.food_x = 0.0
        self.food_y = 0.0
        self.food_ready = False
        self.history = []
        self.tail_clients = []
        self.state = 'starting'
        self.generation = 0
        self.restart_timer = None

        self.create_subscription(Pose, '/turtle1/pose', self.pose_callback, 10)
        self.state_pub = self.create_publisher(GameState, '/game_state', 10)

        self.spawn_cli = self.create_client(Spawn, '/spawn')
        self.kill_cli = self.create_client(Kill, '/kill')
        self.reset_cli = self.create_client(Empty, '/reset')
        for cli in (self.spawn_cli, self.kill_cli, self.reset_cli):
            while not cli.wait_for_service(timeout_sec=1.0):
                self.get_logger().info(f'Waiting for {cli.srv_name} ...')

        self.create_timer(0.05, self.game_loop)
        self.start_game()
        self.get_logger().info('game_manager started')

    def pose_callback(self, msg):
        self.head = (msg.x, msg.y, msg.theta)

    def start_game(self):
        self.generation += 1
        gen = self.generation
        self.state = 'resetting'
        self.score = 0
        self.length = 0
        self.history = []
        self.tail_clients = []
        self.food_ready = False
        fut = self.reset_cli.call_async(Empty.Request())
        fut.add_done_callback(lambda f: self.after_reset(gen))

    def after_reset(self, gen):
        if gen != self.generation:
            return
        self.game_over = False
        self.spawn_food(gen)

    def spawn_food(self, gen):
        if gen != self.generation:
            return
        while True:
            fx = random.uniform(1.5, self.world_size - 1.5)
            fy = random.uniform(1.5, self.world_size - 1.5)
            if self.head is None:
                break
            if math.hypot(fx - self.head[0], fy - self.head[1]) > 2.0:
                break
        req = Spawn.Request()
        req.x = float(fx)
        req.y = float(fy)
        req.theta = 0.0
        req.name = 'food'
        fut = self.spawn_cli.call_async(req)
        fut.add_done_callback(lambda f: self.food_spawned(gen, fx, fy))

    def food_spawned(self, gen, fx, fy):
        if gen != self.generation:
            return
        self.food_x = float(fx)
        self.food_y = float(fy)
        self.food_ready = True
        self.state = 'running'

    def game_loop(self):
        if self.state == 'running' and self.head is not None:
            self.update_game()
        self.publish_state()

    def update_game(self):
        x, y, th = self.head
        self.history.append((x, y, th))
        keep = (self.length + 3) * self.spacing
        if len(self.history) > keep:
            del self.history[:len(self.history) - keep]

        m = self.wall_margin
        if x < m or x > self.world_size - m or y < m or y > self.world_size - m:
            self.end_game('hit the wall')
            return

        for k in range(2, self.length + 1):
            idx = k * self.spacing
            if len(self.history) > idx:
                tx, ty, _ = self.history[-idx - 1]
                if math.hypot(x - tx, y - ty) < self.self_hit_distance:
                    self.end_game('hit its own tail')
                    return

        if self.food_ready:
            if math.hypot(x - self.food_x, y - self.food_y) < self.eating_distance:
                self.eat_food(x, y, th)

        self.move_tail()

    def eat_food(self, x, y, th):
        gen = self.generation
        self.food_ready = False
        self.score += 1
        self.length += 1
        name = f'tail_{self.length}'
        self.tail_clients.append(
            self.create_client(TeleportAbsolute, f'/{name}/teleport_absolute'))

        req = Spawn.Request()
        req.x = float(x)
        req.y = float(y)
        req.theta = float(th)
        req.name = name
        self.spawn_cli.call_async(req)

        kill_req = Kill.Request()
        kill_req.name = 'food'
        fut = self.kill_cli.call_async(kill_req)
        fut.add_done_callback(lambda f: self.spawn_food(gen))
        self.get_logger().info(f'Ate food. Score: {self.score}')

    def move_tail(self):
        for k, cli in enumerate(self.tail_clients, start=1):
            idx = k * self.spacing
            if len(self.history) > idx and cli.service_is_ready():
                tx, ty, tth = self.history[-idx - 1]
                req = TeleportAbsolute.Request()
                req.x = float(tx)
                req.y = float(ty)
                req.theta = float(tth)
                cli.call_async(req)

    def end_game(self, reason):
        self.get_logger().info(f'Game over ({reason}). Final score: {self.score}')
        self.game_over = True
        self.state = 'resetting'
        self.food_ready = False
        self.generation += 1
        self.publish_state()
        self.restart_timer = self.create_timer(1.0, self.restart_once)

    def restart_once(self):
        if self.restart_timer is not None:
            self.restart_timer.cancel()
            self.destroy_timer(self.restart_timer)
            self.restart_timer = None
        self.start_game()

    def publish_state(self):
        msg = GameState()
        msg.score = int(self.score)
        msg.length = int(self.length)
        msg.game_over = bool(self.game_over)
        msg.food_x = float(self.food_x)
        msg.food_y = float(self.food_y)
        self.state_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = GameManager()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()