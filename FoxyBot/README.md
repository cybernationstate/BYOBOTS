# FoxyBot

**[The Singularity](../singularity/README.md)** · Launch the upgraded Linux host, pair with the console, then open **Tools → The Singularity → Create key pair**. The integrated RF-03 board is the first choice for encrypted messages. The separate Windows simulator and offline page have no station.

**BYOBOTS™ · Build Your Own Bots**

**A red panda with nine ringed tails** · 32 axes and 65 menu entries · R4

[![FoxyBot character design and turnaround](design/Character.jpg)](design/Character.jpg)

Round ears, white cheek markings and dark legs identify the red panda (*Ailurus fulgens*). FoxyBot has four articulated legs. Nine striped tails spread from a bronze carrier, with four on either side of the central tail. The setting draws on the bamboo and mountain forests of the eastern Himalayas and southwestern China.

[Save the interactive console](https://raw.githubusercontent.com/cybernationstate/BYOBOTS/main/FoxyBot/Console.html) · [Field guide](Guide.pdf) · [STEP assembly](mechanical/FoxyBot.step) · [Motion catalog](docs/Maneuvers.csv)

## Try it

1. Save `Console.html` locally and open it in a current WebGL 2 browser. The offline simulator starts in **Manual**.
2. Select **Rear** and tap **Fan wave**. Try **Nine-tail bloom** in **Maneuvers**. Return to **Body** and try **Trot** or **Paw**. Under **Axes**, move the fan together or adjust nine individual tail trims, numbered from left to right in the rear view.
3. Drag to rotate the model. **Recenter** resets the view. **Sheet** opens the reference. **Neutral** cancels the current pattern. **Stop** ends motion.

| Three-quarter view | Rear view | Compute envelopes |
| --- | --- | --- |
| ![FoxyBot model](design/Model.jpg) | ![FoxyBot rear](design/Rear.jpg) | ![FoxyBot GPU envelope](design/Compute.jpg) |

[Mobile layout](design/Mobile.jpg) · [Cyber Nation emblem](design/CyberNation.jpg) · [Scene](design/Forest.jpg)

The model uses copper, rust, cream and amber. The viewer projects the brand artwork onto the circular chest seat. The STEP export retains the seat and assembly colors. The GPU bay view shows space reserved for a 323 × 140 × 56 mm RTX 3060, controller and RF carrier. It does not establish thermal performance, cable clearance or fit for every board variant.

## Local host

From the BYOBOTS root, run `python3 restore.py FoxyBot` and then `sh FoxyBot/run.sh` on Linux x86-64. On Windows x64, run `py -3 restore.py FoxyBot` and open `FoxyBot/Start.cmd`. Windows execution is untested. Use the complete private address from the host to pair the control room. For the optional test wallet see [BotChain](../botchain/README.md).

## Development

- [Build and test](docs/Build.md) · [Design and control changes](../docs/Ground-models.md) · [Measured STEP geometry](verification/step.json)
- [Motion coverage](docs/Coverage.md) · [Model inventory](docs/Models.md) · [Radio setup](docs/Radio.md)
- [RF-03 schematic](hardware/Radio/Radio.pdf) · [Host wiring](hardware/wiring.csv) · [Historical engineering files](archive/r3/)

This is a software simulator and appearance study. Bench firmware provides indication only. Physical movement, payload actuation and on-air operation are outside the motion demo.
