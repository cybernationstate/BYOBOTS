# SOTABOTS · Kabosu-P1G R3

Shiba-inspired quadruped with a 12-joint lower body and a full-size GPU bay.

**Engineering prototype and software simulator.** The mobile console controls 23 simulated inputs and 63 maneuvers. No motor driver, live flight stack or physical payload output is enabled. Radio text uses local loopback unless a Linux operator explicitly attaches a modem. This project is for private research and engineering review.

## Start in one minute

1. Extract the full release. Open Console.html in a current WebGL browser for a self-contained preview. The separately supplied Kabosu-P1G-R3.html is the same console.
2. On Linux x86-64, run `sh install.sh` or `sh run.sh` and open the printed address including its fragment. On Windows x64, use Install.cmd or Start.cmd. The cross-built Windows executable is untested. Guide.pdf includes troubleshooting and phone pairing.
3. Select Manual, choose a maneuver and press Stop. Try Tools → Radio → #24693. Use local loopback first.

## Source and evidence

- [Build, operating contract and test commands](docs/Build.md)
- [Native implementation by repository and remaining scope](docs/Coverage.md) and [motion list](docs/Maneuvers.csv)
- [Model inventory, download and validation](docs/Models.md)
- [Off-grid radio and station memory](docs/Radio.md)
- [Radio PCB schematic](hardware/Radio/Radio.pdf) and [wiring update](hardware/wiring-R3.csv)

Full release extras include mechanical CAD, firmware and logic evidence, verification reports, model weights, binaries, source.bundle and SHA256SUMS. Run `python scripts/verify.py` before editing a fresh release. The Git bundle contains source only. Keep third-party terms and origin records intact. Do not redistribute the supplied channel data, training assets or checkpoints without the appropriate rights.
