# What the 50 examples exercise

[Launch library](README.md) / [Engineering](Engineering.md) / [Provenance and original limits](../../Derby/docs/Coverage.md)

![The travelers arrive on distinct routes](art/03-crossing.jpg)

Each row describes one data conversion, calculation or inference example. A passing example checks that path only. None of these rows implies full compatibility with an entire external project.

## Try one

From the restored checkout run `sh Derby/run.sh --replay` and compare the result with [replay.json](../../Derby/verification/replay.json). To examine a single row save the corresponding request below to a private scratch file. The host wrapper changes to the product directory, so supply its absolute path. Choose another row by changing the file and selector. Leave the expected values out of the request.

```sh
python3 - <<'PY'
import json, pathlib
fixture = json.loads(pathlib.Path("Derby/assets/flight.json").read_text())[0]
pathlib.Path("build").mkdir(exist_ok=True)
request = {"op":"skill", "id":fixture["id"], "data":fixture["data"]}
pathlib.Path("build/check.json").write_text(json.dumps(request))
PY
sh Derby/run.sh --job "$PWD/build/check.json"
```

For a leg example use **legs.json** and replace both occurrences of **id** in the request line with **leg**. Compare the returned fields to **expected**. See [implementation](../../Derby/src/skills.cpp) for exact units and shape. The table lists the input fields in each supplied example. Keep dry tests local.

## Position, packets and planning

[Input fixtures](../../Derby/assets/flight.json)

| Selector | Operation | Input fields | Why run this example |
| --- | --- | --- | --- |
| `0` | GeoJSON LineString export | lon_lat_alt | Inspect map vertices in geographic order |
| `1` | MAVLink 2 global position with CRC | hex | Check a global-position export against its expected bytes |
| `2` | MAVLink 2 global position with CRC | hex | Compare the same position format across two consumers |
| `3` | MSP orientation and checksum | hex | Check the attitude record before showing its angles |
| `4` | MSP height and climb rate | hex | Keep altitude units consistent in a height display |
| `5` | Packed RPY and thrust | rpyt_payload | Compare roll, pitch, yaw and collective inputs |
| `6` | World velocity setpoint | generic_payload | Check velocity axes before plotting an arrow |
| `7` | CRSF checksum and 16 packed channels | hex | Confirm the 16 controls survive packing |
| `8` | USB axes map and deadband | usb_axes | Compare neutral and deadband handling on a controller |
| `9` | RTP sequence and payload metadata | rtp_hex | Align sequence and payload details for frame review |
| `10` | WGS84 mission points | fileType, version, mission | Review the order of geographic mission points |
| `11` | Relative-altitude telemetry | latitude_deg, longitude_deg, relative_altitude_m, absolute_altitude_m | Compare relative height with the local origin |
| `12` | 20-value state decomposition | state | Find the state element needed by a policy |
| `13` | NED conversion | kinematics_estimated | Avoid an inverted vertical axis in a map |
| `14` | B-spline sampling | order, pos_pts, knots, traj_id | Plot intermediate points along a smooth line |
| `15` | B-spline sampling with agent ID | order, pos_pts, knots, traj_id, drone_id | Keep two agents’ paths separate in a review |
| `16` | Stamped pose | header, pose | Attach time to a position sample |
| `17` | Parameterized Cypher batch only | records | Inspect the parameter batch without opening a database |
| `18` | Vehicle speed and steering | carState | Compare steering direction with speed |
| `19` | Wheel speed payload | ts, id, hex | Check a wheel-speed display against a payload |
| `20` | Path and speeds | points | Show where a planned path changes speed |
| `21` | Obstacle geometry | perception_obstacle | Preview obstacle bounds in the local scene |
| `22` | Coordinate handedness and yaw | location, rotation | Avoid turning left when a source reports right |
| `23` | Validity-masked samples | x, y, z, valid | Ignore prediction entries marked invalid |
| `24` | First prediction path | pred_xyz | Display the first forecast of motion |
| `25` | Plan to XYZ | planning | Move a plan into viewer coordinates |
| `26` | Detection confidence and box filtering | boxes, cls, conf | Keep only boxes passing the example threshold |
| `27` | Odometry position | pose, header, twist | Compare a pose with the odometry source |
| `28` | Reverse goal-first path | rx, ry | Start a backward-listed route at the correct end |
| `29` | Pose list to XYZ | poses | Reuse a pose sequence as path points |
| `30` | Steer and throttle record | user/angle, user/throttle, user/mode | Review throttle alongside steering |
| `31` | Pose and collision sample | ego_idx, poses_x, poses_y, poses_theta, collisions | Show contact status at a sampled pose |
| `32` | Steered wheel geometry | radius, speed, track, wheelbase | Compare inner and outer turning geometry |
| `33` | Odometry plus forward speed | pose, header, twist | Associate a position with forward velocity |

## Leg and policy conversions

[Input fixtures](../../Derby/assets/legs.json)

| Selector | Operation | Input fields | Why run this example |
| --- | --- | --- | --- |
| `opencat` | Bittle phases and pose decoding | skill, frame | Review the selected frame of a stored skill |
| `doggo` | Sagittal linkage IK | feet | Check a leg target against linkage geometry |
| `minipupper` | Center ticks to radians | counts, zero, rad_per_count | Locate a servo center in angular units |
| `spotmicro` | Configuration-based servo angles | proportional | Compare angle direction to configuration |
| `open_quad` | Stance and swing phase | t, lag, stance, swing_time | Identify the swing portion of a step |
| `mjbots` | Motor ID map | id_radians | Match a joint with its expected device number |
| `cheetah` | Right-first joint reorder | q | Read a right-first joint source in the expected order |
| `go2` | Motor-state array | motor_state | Inspect one motor-state sample per joint |
| `unitree_mujoco` | MuJoCo free-base joint order | qpos | Separate the moving base from the limb states |
| `spot_mini_mini` | Bezier swing evaluation | u, half_stride, height | Preview a curved swing path |
| `extreme_parkour` | Observation layout and action map | action | Check which observation feeds each action |
| `rex` | Indexed simulation joints | names, positions | Look up an indexed simulated joint |
| `champ` | Configured joint names | names, positions | Match incoming labels to the configured limbs |
| `spot` | Vendor joint names | names, positions | Reconcile joint labels across models |
| `walk_these_ways` | Adaptation and body ONNX inference | history | Inspect adaptation and policy outputs on a fixture |
| `rl_sar` | HIMLoco inference and scaling | history | Compare scaled action values to the stored run |
