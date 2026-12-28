# Source coverage | R4

The C++ implementations execute inside the application. These tests cover a specific calculation or data path per project. Passing one sample does not establish behavioral parity with an entire repository. Full firmware, autonomous flight, training, proprietary transports, external data services, radio stacks, simulator physics and hardware controllers still require separate implementation and testing. No executable in the release drives a motor, gear train or hatch.

See src/skills.cpp, assets/flight.json, assets/legs.json and verification/replay.json. The 50 stored examples include their expected outputs. Comparison uses a 0.0002 absolute tolerance for numbers. A Neo4j JSON string is normalized for key order. The shared path planner includes grid search and B-spline evaluation. Filtered detection boxes do not mean a live object detector was run.

| Selector | Pinned source | Native behavior exercised |
|---|---|---|
| 0 | [bilawalsidhu/gods-eye-view](https://github.com/bilawalsidhu/gods-eye-view/tree/7a75f73ec010794d7ce458e7bc297a6c790b4c78) | GeoJSON LineString export |
| 1 | [PX4/PX4-Autopilot](https://github.com/PX4/PX4-Autopilot/tree/8fe762a4514b410efb20b5c9d3b86a7601638aaf) | MAVLink 2 global position with CRC |
| 2 | [ArduPilot/ardupilot](https://github.com/ArduPilot/ardupilot/tree/1aa0c9c3eb2218dc61606f52722bd6d2da3a3f56) | MAVLink 2 global position with CRC |
| 3 | [betaflight/betaflight](https://github.com/betaflight/betaflight/tree/165b25bc5305fd3246e810acb953cfdc0128ba52) | MSP orientation and checksum |
| 4 | [iNavFlight/inav](https://github.com/iNavFlight/inav/tree/3b49f08b74a75b4e5cda30ce68b5b01cf98e917f) | MSP height and climb rate |
| 5 | [bitcraze/crazyflie-firmware](https://github.com/bitcraze/crazyflie-firmware/tree/570b31b99b279892078309bc63ea3d5ecb11fd63) | Packed RPY and thrust |
| 6 | [espressif/esp-drone](https://github.com/espressif/esp-drone/tree/9d5a4f85199ea056f40472b2248e10dcb6988b5c) | World velocity setpoint |
| 7 | [ExpressLRS/ExpressLRS](https://github.com/ExpressLRS/ExpressLRS/tree/ae3e588bd24490777c651413b37b9572468883c5) | CRSF checksum and 16 packed channels |
| 8 | [EdgeTX/edgetx](https://github.com/EdgeTX/edgetx/tree/55c034431b334bc6b0c01dff19f968f67d8b27d7) | USB axes map and deadband |
| 9 | [OpenHD/OpenHD](https://github.com/OpenHD/OpenHD/tree/4aff219e862a489118f99f25b564128756b762fb) | RTP sequence and payload metadata |
| 10 | [mavlink/qgroundcontrol](https://github.com/mavlink/qgroundcontrol/tree/305ec97b00308fa95e942f2a3ae4d44981143603) | WGS84 mission points |
| 11 | [mavlink/MAVSDK](https://github.com/mavlink/MAVSDK/tree/8e263d49e1626581214ef249c9313983a4eb8c11) | Relative-altitude telemetry |
| 12 | [learnsyslab/gym-pybullet-drones](https://github.com/learnsyslab/gym-pybullet-drones/tree/e83aacb76b28986a1794139e9d2a51ce8120b593) | 20-value state decomposition |
| 13 | [microsoft/AirSim](https://github.com/microsoft/AirSim/tree/1ca93f6f77e4e8a39b2b241c1fe2764da4d7dd41) | NED conversion |
| 14 | [HKUST-Aerial-Robotics/Fast-Planner](https://github.com/HKUST-Aerial-Robotics/Fast-Planner/tree/41be219fe4ecc43bf0e0c2b42a523f8755ccc0bd) | B-spline sampling |
| 15 | [ZJU-FAST-Lab/ego-planner-swarm](https://github.com/ZJU-FAST-Lab/ego-planner-swarm/tree/92fe9f7227b2da819133eb8e0e8c7fc000f6ae20) | B-spline sampling with agent ID |
| 16 | [uzh-rpg/agilicious](https://github.com/uzh-rpg/agilicious/tree/50bba456156f6f438bea212c643b02e162442fa7) | Stamped pose |
| 17 | [neo4j/neo4j](https://github.com/neo4j/neo4j/tree/60ecacb5367523cd13217e86342047e25c557632) | Parameterized Cypher batch only |
| 18 | [commaai/openpilot](https://github.com/commaai/openpilot/tree/8acf04083f23506c550aec6d19a8725c7c90a737) | Vehicle speed and steering |
| 19 | [commaai/opendbc](https://github.com/commaai/opendbc/tree/96c175e1b98305ff1e1bacf46004bcfe79306086) | Wheel speed payload |
| 20 | [autowarefoundation/autoware](https://github.com/autowarefoundation/autoware/tree/930efdb886b7d9b4a055b0e390503b065ae08787) | Path and speeds |
| 21 | [ApolloAuto/apollo](https://github.com/ApolloAuto/apollo/tree/706a47a971c1a8d6f671fe86c0bb58c4a35d014e) | Obstacle geometry |
| 22 | [carla-simulator/carla](https://github.com/carla-simulator/carla/tree/8bc8bde3b344d993d2bf5d811716fb9ee3fbd057) | Coordinate handedness and yaw |
| 23 | [waymo-research/waymax](https://github.com/waymo-research/waymax/tree/a64dfec9be8576b60d9cecc94f406d9812d4a7d0) | Validity-masked samples |
| 24 | [NVlabs/alpamayo](https://github.com/NVlabs/alpamayo/tree/11a0e01c13a5622377c45ee37d653351453ec43b) | First prediction path |
| 25 | [OpenDriveLab/UniAD](https://github.com/OpenDriveLab/UniAD/tree/609ee083ea51c3521c323f1279dfc4cee0e60467) | Plan to XYZ |
| 26 | [ultralytics/ultralytics](https://github.com/ultralytics/ultralytics/tree/e9f47bdc4bd272ecc0c7c32dcf3a4bb120d40649) | Detection confidence and box filtering |
| 27 | [hku-mars/FAST_LIO](https://github.com/hku-mars/FAST_LIO/tree/7cc4175de6f8ba2edf34bab02a42195b141027e9) | Odometry position |
| 28 | [AtsushiSakai/PythonRobotics](https://github.com/AtsushiSakai/PythonRobotics/tree/ef64608ceb0012f2a0b3d532fddc80243e807cfa) | Reverse goal-first path |
| 29 | [ros-navigation/navigation2](https://github.com/ros-navigation/navigation2/tree/b0008676498551f7c02bc8c195349b437e5a0323) | Pose list to XYZ |
| 30 | [autorope/donkeycar](https://github.com/autorope/donkeycar/tree/8d04d564c138473d6cdde5045276e7ada0781dcd) | Steer and throttle record |
| 31 | [f1tenth/f1tenth_gym](https://github.com/f1tenth/f1tenth_gym/tree/4fdb9c7e6fb7c701290f4dc18377d07c1681724f) | Pose and collision sample |
| 32 | [nasa-jpl/open-source-rover](https://github.com/nasa-jpl/open-source-rover/tree/725d5b7e10a92ba8dc64480ce287313c68fa150f) | Steered wheel geometry |
| 33 | [linorobot/linorobot2](https://github.com/linorobot/linorobot2/tree/e781faab1f15f6178dc32352419db12170d69c3a) | Odometry plus forward speed |
| opencat | [PetoiCamp/OpenCat-Quadruped-Robot](https://github.com/PetoiCamp/OpenCat-Quadruped-Robot/tree/f4283c6bf7f8d2c0d8b50e1c434a334904f8db94) | Bittle phases and pose decoding |
| doggo | [Nate711/StanfordDoggoProject](https://github.com/Nate711/StanfordDoggoProject/tree/ce5716b5941739a006ec604669bca5676f265dc1) | Sagittal linkage IK |
| minipupper | [mangdangroboticsclub/minipupper](https://github.com/mangdangroboticsclub/minipupper/tree/9a3611d9c7cf6326b4603793c03acf273c3ec51b) | Center ticks to radians |
| spotmicro | [mike4192/spotMicro](https://github.com/mike4192/spotMicro/tree/2bbaabcea1cbe06931385726dfeac858cdd2c3b1) | Configuration-based servo angles |
| open_quad | [adham-elarabawy/open-quadruped](https://github.com/adham-elarabawy/open-quadruped/tree/b0ab4fa599f94460828bf3aa4514240ae917ed38) | Stance and swing phase |
| mjbots | [mjbots/quad](https://github.com/mjbots/quad/tree/8ce3bc4ae14e033fea38d88b6a1f46c349e871d6) | Motor ID map |
| cheetah | [mit-biomimetics/Cheetah-Software](https://github.com/mit-biomimetics/Cheetah-Software/tree/c71c5a138d3e418cc833e94e25357ceea8955daa) | Right-first joint reorder |
| champ | [chvmp/champ](https://github.com/chvmp/champ/tree/7f7d91724dc9cae43d5c3868821f4f8b79877d1a) | Configured joint names |
| spot | [boston-dynamics/spot-sdk](https://github.com/boston-dynamics/spot-sdk/tree/04537ddafe0641d1751af3eb9e76cb785fc18594) | Vendor joint names |
| go2 | [abizovnuralem/go2_ros2_sdk](https://github.com/abizovnuralem/go2_ros2_sdk/tree/b440609591a249e7bdd4bbc88e056a3660575447) | Motor-state array |
| unitree_mujoco | [unitreerobotics/unitree_mujoco](https://github.com/unitreerobotics/unitree_mujoco/tree/1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7d) | MuJoCo free-base joint order |
| spot_mini_mini | [OpenQuadruped/spot_mini_mini](https://github.com/OpenQuadruped/spot_mini_mini/tree/c7e4905be176c63fa0e68a09c177b937e916fa60) | Bezier swing evaluation |
| rex | [nicrusso7/rex-gym](https://github.com/nicrusso7/rex-gym/tree/26663048bd3c3da307714da4458b1a2a9dc81824) | Indexed simulation joints |
| walk_these_ways | [Improbable-AI/walk-these-ways](https://github.com/Improbable-AI/walk-these-ways/tree/0e7236bdc81ce855cbe3d70345a7899452bdeb1c) | Adaptation and body ONNX inference |
| extreme_parkour | [chengxuxin/extreme-parkour](https://github.com/chengxuxin/extreme-parkour/tree/d2ffe27ba59a3229fad22a9fc94c38010bb1f519) | Observation layout and action map |
| rl_sar | [fan-ziqi/rl_sar](https://github.com/fan-ziqi/rl_sar/tree/376d42c9b128f963ab08579762d5a216a976ce39) | HIMLoco inference and scaling |

## Additional coverage

| Project | Inherited implementation | Outside the verified scope |
|---|---|---|
| Qwen2.5-Omni | Local CPU GGUF text | Speech, vision and audio path |
| ACE Music Flash | C++ prompt graph and pinned installer | Native audio generation or a tested ComfyUI render |
| CoDance, G1 Deploy, G1 Moves, SONIC-K1 | Reference clips and projected motions, selected ONNX policies | Full humanoid choreography and hardware gait controllers |
| Microduck | Pickup detector | Whole robot firmware |
| Plato’s Key, Plato’s Imprint and TABULARASA | Aligned numerical targets, protected block update, bounded validation, donor-free reload | General latent communication, all-model imprinting or proof of saturated learning |
| Universal Brain | XTiny and a laboratory student | Calibrated human control |
| Packet communications | RF-03 serial, local KISS UI, signed and encrypted peer mail, WASM clips and slow-scan images. See [tests and limitations](../../singularity/README.md). | Complete station distribution, external network services, arbitrary gateways and repeater transmit automation |

## Buttons

Look up every button in docs/Maneuvers.csv. A projection is a normalized visualization, not a hardware trajectory. Bittle balance/up and calib/zero share their respective poses. Five named FoxyBot movements are synthesized from linkage kinematics. FoxyBot pose lock suppresses body travel while showing feet. Drone buttons run finite, authored motion studies. They do not execute vendor autopilots. Story and math activities stay local to the display.

The current ground profiles add three original skate routines and two tail routines. See [Ground models](../../docs/Ground-models.md) for their controls and test scope.
