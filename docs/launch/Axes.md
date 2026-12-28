# Every control axis

[Launch library](README.md) / [Operator features](Features.md) / [Engineering](Engineering.md)

![Workshop views of the three designs](art/07-workshop.jpg)

**Manual → Axes**. Start centered. Move one slider slightly, watch the model and tap the value to zero it. For a switch such as Pose lock use the positive end and return to zero. Center all axes and Stop when finished. Use the exact case and spaces below for named ROS input. Each profile starts at index 0. Values are normalized commands, never joint angles in degrees. [Axis table](data/axes.csv)

## Derby

[Derby exercise](Derby.md) · [Source](../../Derby/assets/axes.json)

| Index | Exact label | How to isolate the response |
| --- | --- | --- |
| 0 | Forward | Roll forward for a straight pass |
| 1 | Lean right | Lean for a carve |
| 2 | Turn right | Steer around the rink |
| 3 | Torso pitch | Tilt the torso independently |
| 4 | Head pan | Aim the visor horizontally |
| 5 | Head tilt | Look up or down |
| 6 | Waist twist | Turn the waist without steering |
| 7 | Left swing | Swing this arm fore and aft |
| 8 | Left raise | Raise this arm for a wave |
| 9 | Left elbow | Change elbow bend |
| 10 | Left wrist | Rotate the wrist for a gesture |
| 11 | Left grip | Close or open the grip |
| 12 | Right swing | Swing this arm fore and aft |
| 13 | Right raise | Raise this arm for a wave |
| 14 | Right elbow | Change elbow bend |
| 15 | Right wrist | Rotate the wrist for a gesture |
| 16 | Right grip | Close or open the grip |
| 17 | Left front axle | With Axle override, isolate this truck |
| 18 | Right front axle | With Axle override, isolate this truck |
| 19 | Left rear axle | With Axle override, isolate this truck |
| 20 | Right rear axle | With Axle override, isolate this truck |
| 21 | Axle override | Let truck inputs replace the assisted drive |
| 22 | Left stride | Set stride in place of the cruise cycle |
| 23 | Left knee lift | Flex this knee for weight transfer |
| 24 | Left skate yaw | Change the skate heading |
| 25 | Right stride | Set stride in place of the cruise cycle |
| 26 | Right knee lift | Flex this knee for weight transfer |
| 27 | Right skate yaw | Change the skate heading |

## FoxyBot

[FoxyBot exercise](FoxyBot.md) · [Source](../../FoxyBot/assets/axes.json)

| Index | Exact label | How to isolate the response |
| --- | --- | --- |
| 0 | Forward | Advance the gait |
| 1 | Side step | Move laterally |
| 2 | Turn right | Turn through an arc |
| 3 | Body height | Adjust stance height |
| 4 | Head pan | Look left or right |
| 5 | Head tilt | Nod the head |
| 6 | Fan sweep | Sweep all nine roots |
| 7 | Body roll | Lean the body sideways |
| 8 | Body pitch | Pitch the body |
| 9 | Fan lift | Raise the fan as a unit |
| 10 | FL • hip | Pose lock, then isolate this hip |
| 11 | FL • thigh | Pose lock, then swing this thigh |
| 12 | FL • knee | Pose lock, then flex this knee |
| 13 | FR • hip | Pose lock, then isolate this hip |
| 14 | FR • thigh | Pose lock, then swing this thigh |
| 15 | FR • knee | Pose lock, then flex this knee |
| 16 | RL • hip | Pose lock, then isolate this hip |
| 17 | RL • thigh | Pose lock, then swing this thigh |
| 18 | RL • knee | Pose lock, then flex this knee |
| 19 | RR • hip | Pose lock, then isolate this hip |
| 20 | RR • thigh | Pose lock, then swing this thigh |
| 21 | RR • knee | Pose lock, then flex this knee |
| 22 | Pose lock | Suppress automatic gait for individual leg poses |
| 23 | Tail 1 trim | Adjust root 1 independently, rear-view left |
| 24 | Tail 2 trim | Adjust root 2 independently, rear-view left |
| 25 | Tail 3 trim | Adjust root 3 independently, rear-view left |
| 26 | Tail 4 trim | Adjust root 4 independently, rear-view left |
| 27 | Tail 5 trim | Adjust root 5 independently, center |
| 28 | Tail 6 trim | Adjust root 6 independently, rear-view right |
| 29 | Tail 7 trim | Adjust root 7 independently, rear-view right |
| 30 | Tail 8 trim | Adjust root 8 independently, rear-view right |
| 31 | Tail 9 trim | Adjust root 9 independently, rear-view right |

## Riff-Deck

[Riff-Deck exercise](Riff-Deck.md) · [Source](../../Riff-Deck/assets/axes.json)

| Index | Exact label | How to isolate the response |
| --- | --- | --- |
| 0 | Pitch forward | Translate along the nose direction |
| 1 | Roll right | Translate across the lane |
| 2 | Yaw right | Rotate aircraft heading |
| 3 | Climb | Increase the height target |
| 4 | Camera pan | Pan independently of yaw |
| 5 | Camera tilt | Change the camera elevation |
| 6 | Rotor 01 trim | Offset only this simulated rotor channel |
| 7 | Rotor 02 trim | Offset only this simulated rotor channel |
| 8 | Rotor 03 trim | Offset only this simulated rotor channel |
| 9 | Rotor 04 trim | Offset only this simulated rotor channel |
| 10 | Rotor 05 trim | Offset only this simulated rotor channel |
| 11 | Rotor 06 trim | Offset only this simulated rotor channel |
| 12 | Rotor 07 trim | Offset only this simulated rotor channel |
| 13 | Rotor 08 trim | Offset only this simulated rotor channel |
| 14 | Gear travel | Check the retractable gear envelope |
| 15 | Land | Request a descent to the floor |

FL, FR, RL and RR mean front left, front right, rear left and rear right. Sticks return to center when released. Axes hold until changed or cleared.

## Experimental fourth profile

Native profile 3 has ten input names. It is a developer test, outside the three product consoles.

Surge, Sway, Yaw, Dive, Roll, Pitch, Thruster 1, Thruster 2, Thruster 3, Thruster 4.
