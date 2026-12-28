# Riff-Deck

**[The Singularity](../singularity/README.md)** · Launch the upgraded Linux host, pair with the console, then open **Tools → The Singularity → Create key pair**. The integrated RF-03 board is the first choice for encrypted messages. The separate Windows simulator and offline page have no station.

**BYOBOTS™ · Build Your Own Bots**

Eight-rotor Amp Cruiser design with onboard compute, speaker pockets and a bottom prize cassette.

[Field guide](Guide.pdf) · [Motion catalog](docs/Maneuvers.csv) · [Flight assembly](mechanical/Flight.png)

**Engineering prototype and software simulator.** The mobile console controls 16 simulated inputs and 13 maneuvers. No motor driver, live flight stack or physical payload output is enabled. The standalone page keeps drafts local. This project is for private research and engineering review.

## Start in one minute

1. For a self-contained preview, save [Console.html](https://raw.githubusercontent.com/cybernationstate/BYOBOTS/main/Riff-Deck/Console.html) and open it in a WebGL 2 browser. For the installed application, run `python3 restore.py Riff-Deck` from the BYOBOTS repository root, then enter `Riff-Deck/`.
2. On Linux x86-64, run `sh install.sh` or `sh run.sh` and open the printed address including its fragment. On Windows x64, use Install.cmd or Start.cmd. The cross-built Windows executable is untested. Guide.pdf includes troubleshooting and phone pairing.
3. Select Manual, choose a maneuver and press Stop. Try Tools → Radio → #24693. Use local loopback first.

## Prize exercise

Stop at the origin on the ground. Open Tools → Prize hatch and issue a single claim. Save the image. Load that image to test scanning or scan the guest's copy. Close the panel, choose Manual and return to Prize hatch. Select Hover over mat. Once steady, independently confirm that the mat and perimeter are empty and select Open bottom hatch once. The visualizer shows the parcel dropping through the floor while the drone remains aloft. Use Sticks → Land before reloading. A rejected or expired claim requires another ground issue. This is a simulator exercise only. See Guide.pdf for validation limits.

## Source and evidence

- [Build, operating contract and test commands](docs/Build.md)
- [Native implementation by repository and remaining scope](docs/Coverage.md) and [motion list](docs/Maneuvers.csv)
- [Model inventory, download and validation](docs/Models.md)
- [Off-grid radio and station memory](docs/Radio.md)
- [Radio PCB schematic](hardware/Radio/Radio.pdf) and [wiring update](hardware/wiring-R3.csv)

Full release extras include mechanical CAD, firmware and logic evidence, verification reports, model weights, binaries, source.bundle and SHA256SUMS. Run `python scripts/verify.py` before editing a fresh release. The Git bundle contains source only. Keep third-party terms and origin records intact. Do not redistribute the supplied channel data, training assets or checkpoints without the appropriate rights.
