# Derby

**[The Singularity](../singularity/README.md)** · Launch the upgraded Linux host, pair with the console, then open **Tools → The Singularity → Create key pair**. The integrated RF-03 board is the first choice for encrypted messages. The separate Windows simulator and offline page have no station.

**BYOBOTS™ · Build Your Own Bots**

**A skating android, 1,000 mm tall** · 28 axes and 28 menu entries · R4

[![Derby character design and turnaround](design/Character.jpg)](design/Character.jpg)

Derby dances on two permanently integrated quad skates. Each boot has a toe stop, two trucks and four cyan wheels. The standing assembly measures 1,000 mm (39.37 inches) from the floor to the crown. The orange stripe, cyan eyes and two aerials echo the Cyber Nation robot.

[Save the interactive console](https://raw.githubusercontent.com/cybernationstate/BYOBOTS/main/Derby/Console.html) · [Field guide](Guide.pdf) · [STEP assembly](mechanical/Derby.step) · [Motion catalog](docs/Maneuvers.csv)

## Try it

1. Save `Console.html` locally and open it in a current WebGL 2 browser. The offline simulator starts in **Manual**.
2. Tap **Two-step** to start the eight-second dance. Try **Slalom** and open **Maneuvers** for **Toe jam**. Under **Axes**, change each leg’s stride, knee lift and skate yaw. **Axle override** gives separate control of all four trucks.
3. Drag to rotate the model. **Recenter** resets the view. **Sheet** opens the reference. **Neutral** cancels the current pattern. **Stop** ends motion.

| Three-quarter view | Rear view | Compute envelopes |
| --- | --- | --- |
| ![Derby model](design/Model.jpg) | ![Derby rear](design/Rear.jpg) | ![Derby GPU envelope](design/Compute.jpg) |

[Mobile layout](design/Mobile.jpg) · [Cyber Nation emblem](design/CyberNation.jpg) · [Scene](design/Rink.jpg)

The model uses graphite, cyan, pearl white and racing orange. The viewer projects the brand artwork onto the circular chest seat. The STEP export retains the seat and assembly colors. The GPU bay view shows space reserved for a 323 × 140 × 56 mm RTX 3060, controller and RF carrier. It does not establish thermal performance, cable clearance or fit for every board variant.

## Local host

From the BYOBOTS root, run `python3 restore.py Derby` and then `sh Derby/run.sh` on Linux x86-64. On Windows x64, run `py -3 restore.py Derby` and open `Derby/Start.cmd`. Windows execution is untested. Use the complete private address from the host to pair the control room. For the optional test wallet see [BotChain](../botchain/README.md).

## Development

- [Build and test](docs/Build.md) · [Design and control changes](../docs/Ground-models.md) · [Measured STEP geometry](verification/step.json)
- [Motion coverage](docs/Coverage.md) · [Model inventory](docs/Models.md) · [Radio setup](docs/Radio.md)
- [RF-03 schematic](hardware/Radio/Radio.pdf) · [Host wiring](hardware/wiring.csv) · [Historical engineering files](archive/r3/)

This is a software simulator and appearance study. Bench firmware provides indication only. Physical movement, payload actuation and on-air operation are outside the motion demo.
