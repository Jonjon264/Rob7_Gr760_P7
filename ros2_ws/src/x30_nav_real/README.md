# x30_nav_real: Nav2 on the real X30, run from a PC

Navigation only (Nav2 Humble: SmacPlanner2D + MPPI + velocity smoother). Localization, `/lidar_points`, `/odom`,
`/leg_odom` and TF come from the robot through the Pi's ROS1 bridge. Output: **`/cmd_vel`** (bridged back to the robot).

```
robot (ROS1) -> Pi bridge -> DDS over LAN -> PC: pointcloud_to_laserscan -> /scan -> Nav2 -> /cmd_vel -> DDS -> Pi bridge -> robot
```

## Setup (once)
1. **Pi:** `/leg_odom` is already added to `docker/main/config/topics.yaml` (and `docker/bridge/...`). Pull, restart the bridge.
   If the Pi uses the peer-list `cyclonedds.xml`, add the PC's IP as a `<Peer>` there too.
2. **PC:** `cd docker/nav_pc && cp .env.example .env`, set `PC_IP` (PC's address on the robot network) and `PI_IP`.
3. **Clocks:** PC and robot must agree (chrony on the PC with `server <PI_IP> iburst`, and the Pi/robot as the time source).
   Skew shows up as TF "extrapolation" errors and an empty costmap.

## Run (PC)
```
cd docker/nav_pc && docker compose up --build        # builds the package inside the container and launches it
# extra args: NAV_ARGS="odom_tf:=true rviz:=true" in .env
```

## Check, with the robot standing still (docker compose run nav bash)
```
ros2 topic hz /lidar_points /leg_odom /odom      # arriving from the Pi? if not: PC_IP/PI_IP, firewall, bridge
ros2 run tf2_ros tf2_echo map base_link          # fails -> launch with odom_tf:=true
ros2 topic echo /lidar_points --once --field header          # note frame_id
ros2 run tf2_ros tf2_echo base_link <frame_id>               # fails -> lidar_tf:="x y z yaw pitch roll base_link <frame_id>"
ros2 topic hz /scan                              # ~10 Hz; view /scan and both costmaps in RViz (rviz:=true)
```
Floor visible in `/scan`: raise `min_height` in `config/scan.yaml`. Own legs visible: raise `range_min`.

## First drive
Robot in non-manual mode, `/vel_source` = 2, heartbeat running (API doc 2.4.3, 1.1), the robot's own navigation off
(only one publisher on `/cmd_vel`). Someone on the remote controller. Send a 1-2 m goal with RViz "2D Goal Pose" or:
```
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: map}, pose: {position: {x: X, y: Y}, orientation: {w: 1.0}}}}"
```
Compare `/cmd_vel` with `/cmd_vel_corrected`; if the latter is much smaller, the elevation-map module is limiting.

## Running from the PC: things to know
- **Link drop:** if Wi-Fi drops, the robot stops receiving `/cmd_vel`. Keep the remote/e-stop in hand. Ethernet to the Pi is safer.
- **Bandwidth:** `/lidar_points` crosses the network to the PC. If Wi-Fi struggles, run
  `ros2 launch x30_nav_real scan.launch.py` on the Pi (needs `ros-humble-pointcloud-to-laserscan` in the Pi image) and
  start the PC with `scan:=false`; only `/scan` then crosses.
- **Namespaces:** topics are global (`/scan`, `/leg_odom`, `navigate_to_pose`); do not launch inside `PushRosNamespace`.
- **Assumed:** frames `map`/`odom`/`base_link`, footprint 0.84 x 0.44 m (sim body, not measured), speed limits
  0.5 fwd / -0.2 back / 0.4 rad/s (X30 walk gait max 1.2 / 0.75 / 0.45). Edit `config/nav2_params.yaml`.
- `reach_module` still sends ROS1 `/move_base/goal`, which this stack ignores; use `/goal_pose` or the action for now.

Other pieces: `config/` (Nav2 + scan params), `map/` (lab map, same as `Map/MapFiles/Map1`), `scripts/odom_tf.py` (TF fallback), `launch/`.
