# SSOTABOTS

[![Pip shares a glowing puzzle block with a child, Kabosu P1G gives a high five, and Riff-Deck plays music for dancers at a neon rooftop festival.](images/SSOTABOTS-Party.jpg)](https://raw.githubusercontent.com/cybernationstate/SSOTABOTS/main/images/SSOTABOTS-Party.png)

Three independently runnable robot simulators share a C++20 motion engine, a mobile console and optional ROS 2 transport. Each directory contains its own sources, configuration, controls, design files, test evidence and Git history bundle.

| [Pip](Pip/) | [Kabosu P1G](Kabosu-P1G/) | [Riff-Deck](Riff-Deck/) |
| :---: | :---: | :---: |
| ![Pip rover](images/Pip/mechanical/gpu/Hero.jpg) | ![Kabosu quadruped](images/Kabosu-P1G/mechanical/gpu/Hero.jpg) | ![Riff-Deck octocopter](images/Riff-Deck/mechanical/Flight.jpg) |
| Wheeled companion | Shiba quadruped | Amp Cruiser octocopter |
| 22 axes · 25 maneuvers | 23 axes · 63 menu entries | 16 axes · 13 maneuvers |
| [Guide](Pip/Guide.pdf) · [Console](Pip/Console.html) · [STEP](Pip/mechanical/gpu/Pip.step) | [Guide](Kabosu-P1G/Guide.pdf) · [Console](Kabosu-P1G/Console.html) · [STEP](Kabosu-P1G/mechanical/gpu/Kabosu_P1G_R3.step) | [Guide](Riff-Deck/Guide.pdf) · [Console](Riff-Deck/Console.html) · [STEP](Riff-Deck/mechanical/Riff-Deck.step) |

[Download all 25 images in PNG and JPEG](https://raw.githubusercontent.com/cybernationstate/SSOTABOTS/main/images/SSOTABOTS-Images.zip) · [Browse individual images and direct downloads](images/README.md)

## BotCoin on BotChain

Pip, Kabosu P1G and Riff-Deck can exchange **BotCoin** on **BotChain**, an independent C++20 ledger for an enrolled robot fleet. Use the paired mobile wallet to approve payments. The robots verify and sign blocks over IP, the RF-03 serial board, or a local DigiPi KISS modem. A pair can reach consensus entirely over the data radio.

[Install the validator and pair a wallet](botchain/README.md) · [Network and radio setup](botchain/README.md#connect-the-fleet) · [Security assessment scope](botchain/SECURITY.md)

This is a test network with no real-money value or independent certification. The source build enables the wallet. The historical R3 downloads and offline HTML retain their original features.

## Run offline

Download the desired `Console.html` and open it in a current browser with WebGL 2. All three pages are self-contained. To run the native host or inspect the full R3 packages, clone this repository and restore the files with Python 3.9 or newer.

```sh
git clone https://github.com/cybernationstate/SSOTABOTS.git
cd SSOTABOTS
python3 restore.py
```

On Windows, use `py -3 restore.py`. To restore one product, append its exact directory name, for example `python3 restore.py Kabosu-P1G`. The restore requires no network connection. It reads the [package index](packages/index.json), verifies each part, installs the shared model weights, executables and geometry into the product folders and checks 8,995 files across the three full releases. Identical existing files are skipped. Modified files stop verification. Use `python3 restore.py --check` to verify a restored checkout.

Run `sh Riff-Deck/run.sh` on Linux x86-64 or open `Riff-Deck\Start.cmd` on Windows x64. Substitute either other product name to launch it. Linux was tested. The cross-built Windows application remains untested. For installation, phone pairing and troubleshooting see the product guides.

## Watch the bottom hatch

To try Riff-Deck’s prize exercise, open **Tools → Prize hatch**, issue a QR ticket while stopped on the ground and scan its saved image. Switch to Manual, return to the hatch panel and choose **Hover over mat**. Check the simulated area is clear and select **Open bottom hatch once**. The underside view follows the packet while the aircraft holds its height.

![Simulated QR redemption and bottom release at 0.70 m](images/Riff-Deck-Hatch.jpg)

## Build the native host

From this directory on Linux with a C++20 compiler, CMake 3.20 or later and OpenSSL development headers, run the following. Set `product` to any directory above.

```sh
product=Riff-Deck
cmake -S "$product" -B "build/$product" -DCMAKE_BUILD_TYPE=Release
cmake --build "build/$product" --parallel 2
ctest --test-dir "build/$product" --output-on-failure
"./build/$product/sota" --root "$product" --self-test
"./build/$product/sota" --root "$product" --replay
"./build/$product/sota" --root "$product"
```

For the paired console, open the complete address printed by the host. Keep the pairing key private. Stop the server with Ctrl+C.

## Scope

These are engineering simulations. The software does not actuate a physical robot, pilot an aircraft or dispense a real payload. Review each product’s `docs/Coverage.md` for the specific behaviors tested and `docs/Build.md` for ROS 2 and platform details.

## Inside the packages

- [Motion and coverage](Riff-Deck/docs/Coverage.md) records 50 scoped behavior checks. The integration does not reproduce every feature of every upstream project.
- [Model inventory](Pip/docs/Models.md) describes the XTiny research student, donor policies, offline inference and optional large downloads. R3 includes the installation scripts for Unsloth Q4_K_M and ComfyUI ACE Q4. The synthetic student tests do not establish human brain control.
- [Radio design](Kabosu-P1G/docs/Radio.md) describes the shared PCB design and 24,693 records from 144 files. The database includes closed, private and off-air listings. The default peer test runs in loopback. Listing a channel grants no permission to transmit.
- Each product’s `source.bundle` preserves its original source snapshot and tag. To inspect one separately, run `git clone Pip/source.bundle pip-source`. Those smaller snapshots omit release data. This combined repository includes all three full R3 packages. The nested publishing scripts concern the earlier standalone snapshots.
- The bundled Linux ROS 2 runtime, CAD clearances, model checks and browser test results are documented in each product’s `verification/` directory. No physical actuation, airworthiness or live dispensing has been validated.

## Terms

Retain the repository’s [Apache 2.0 license](LICENSE) and individual third-party notices. Hardware references, models, station data, trademarks and motion assets have separate provenance and terms. See each product’s `third_party/`, `vendor/`, `bin/ros/licenses/` after restoration, and [XTiny model card](Pip/models/xtiny/README.md). Check applicable rights before reuse or redistribution.
