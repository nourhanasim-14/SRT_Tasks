# ROS 2 Worm Game in Turtlesim

A worm (snake) game that plays itself inside turtlesim. `turtle1` is the head, a second turtle is the food, and every piece of food adds a tail segment. The worm hits a wall or its own tail, the game restarts.

Built for the SRT ROS 2 session task.

## Requirements
- Ubuntu 24.04
- ROS 2 Jazzy (`ros-jazzy-desktop`, which includes turtlesim and rqt)
- colcon

## Packages
| Package | Type | Contents |
|---|---|---|
| `worm_interfaces` | ament_cmake | `GameState.msg` and `Hunt.action` |
| `worm_game` | ament_python | `game_manager`, `hunt_server`, `hunt_client`, config and launch file |

## Build
```
cd ~/worm_ws
colcon build
source install/setup.bash
```

## Run
One command starts turtlesim and all the nodes:
```
source ~/worm_ws/install/setup.bash
ros2 launch worm_game worm_game.launch.py
```
The worm plays by itself. No keyboard input is needed.

## Check the interfaces
```
ros2 interface show worm_interfaces/msg/GameState
ros2 interface show worm_interfaces/action/Hunt
```

## Inspect the running game
```
ros2 node list
ros2 topic list -t
ros2 topic echo /game_state
ros2 action list -t
rqt_graph
```

## How it works
| Node | Job |
|---|---|
| `turtlesim_node` | The simulator. Publishes `/turtle1/pose` and listens to `/turtle1/cmd_vel` |
| `game_manager` | Spawns food (`/spawn`), removes it (`/kill`), grows and moves the tail, checks wall and self collisions, restarts (`/reset`), publishes `/game_state` |
| `hunt_client` | Reads `/game_state` and sends the food position as a `Hunt` goal. Cancels the goal on game over |
| `hunt_server` | Action server. Drives the head to the target with `/turtle1/cmd_vel`, publishes the distance as feedback, returns whether the target was reached. The goal can be cancelled |

## Custom interfaces
**GameState message** (`/game_state`): `int32 score`, `int32 length`, `bool game_over`, `float32 food_x`, `float32 food_y`

**Hunt action** (`/hunt`):
- Goal: `target_x`, `target_y`, `tolerance`
- Result: `reached`
- Feedback: `distance`

## Parameters
Loaded from `src/worm_game/config/params.yaml`:
- `game_manager`: `eating_distance`, `wall_margin`, `world_size`, `tail_spacing`, `self_hit_distance`
- `hunt_server`: `linear_gain`, `angular_gain`, `max_speed`
- `hunt_client`: `tolerance`

## Demo
- Game video: PASTE_LINK_HERE
- Code review video: PASTE_LINK_HERE

Screenshots and the `rqt_graph` image are in `docs/pictures/`. Notes on exploring turtlesim are in `docs/notes.md`.