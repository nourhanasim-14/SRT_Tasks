# Turtlesim Exploration Notes

## Goal
Before building the worm game, I explored turtlesim to see what it offers
(topics, services and actions), because the game will depend on them.

## Setup
- Ubuntu 24.04 with ROS 2 Jazzy
- Checked the setup with `printenv ROS_DISTRO` (printed `jazzy`) and
  `ros2 pkg list | grep turtlesim`
- Started the simulator with `ros2 run turtlesim turtlesim_node`
- Used a second terminal pane for all other commands, because the first one
  stays busy while turtlesim runs

## What I did and what I learned

### 1. Listing what is running
- `ros2 node list` showed the `/turtlesim` node.
- `ros2 topic list -t` and `ros2 service list -t` showed the topics and
  services with their message types.

### 2. Topics (continuous streams)
- `/turtle1/cmd_vel` (`geometry_msgs/msg/Twist`): turtlesim listens to this.
  I published a speed command to it and the turtle moved forward.
- `/turtle1/pose` (`turtlesim/msg/Pose`): turtlesim publishes the turtle's
  position here (`x`, `y`, `theta`, and the velocities).
  Running `ros2 topic echo /turtle1/pose` keeps printing until I press Ctrl+C.
  The game will use this to check for wall hits and for the distance to the food.

### 3. Services (one request, one answer)
- `/spawn` (`turtlesim/srv/Spawn`): creates a new turtle at the given `x`, `y`
  and `theta` with a name I choose. I created a turtle called `food`.
- `/kill` (`turtlesim/srv/Kill`): removes a turtle by name. The `food`
  turtle disappeared.
- `/reset` (`std_srvs/srv/Empty`): restarts the simulation and removes the extra
  turtles. The game will use it to restart after game over.

### 4. rqt_graph
- At first the graph was empty. I changed the view to **Nodes/Topics (all)**,
  unticked **Dead sinks** and **Leaf topics**, and refreshed it.
- It showed that `/turtlesim` publishes `/turtle1/pose` and
  `/turtle1/color_sensor`, and subscribes to `/turtle1/cmd_vel`.
- It also showed that turtlesim has its own action, `rotate_absolute`, which
  is similar to the `Hunt` action I will write later.

## How this connects to the worm game
| Game part | ROS tool |
|---|---|
| Head | `turtle1` |
| Food | a second turtle created with `/spawn` and removed with `/kill` |
| Eating and wall check | position from `/turtle1/pose` |
| Moving the worm | speed commands on `/turtle1/cmd_vel` |
| Tail | extra turtles created with `/spawn` |
| Restart | `/reset` |

## Problems I faced
- Commands typed in the terminal where turtlesim was running did nothing,
  so I used a separate terminal pane.
- `rqt_graph` looked empty until I changed the filters.

## Screenshots
Saved in `docs/pictures/`.
