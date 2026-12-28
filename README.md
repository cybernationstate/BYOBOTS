# ![BYOBOTS™ · Build Your Own Bots](brand/BYOBOTS.svg)

**BYOBOTS™** (Build Your Own Bots) is a Cyber Nation State, Incorporated project. Explore three robot designs, run their motion controllers in your browser, or build a native C++20 host with ROS 2.

[Try the simulators](#run-offline) · [Upgrade an existing installation](docs/BYOBOTS.md) · [Build from source](#build-the-native-host) · [Gallery](images/README.md) · [Launch library](docs/launch/README.md) · [Astra production brief](docs/Astra.md)

[![Derby skates with a child on a rooftop rink. FoxyBot greets a guest on four paws while Riff-Deck flies over the party.](images/BYOBOTS-Party.jpg)](images/BYOBOTS-Party.png)

**Derby** dances on eight wheels. **FoxyBot** walks on four paws and moves nine ringed tails. **Riff-Deck** carries the sound system. Each simulator includes a self-contained 3D console, a C++20 controller and optional ROS 2 transport.

| [Derby](Derby/) | [FoxyBot](FoxyBot/) | [Riff-Deck](Riff-Deck/) |
| :---: | :---: | :---: |
| [![Derby, a skating android](Derby/design/Model.jpg)](Derby/design/Character.jpg) | [![FoxyBot, a red panda](FoxyBot/design/Model.jpg)](FoxyBot/design/Character.jpg) | ![Riff-Deck octocopter](images/Riff-Deck/mechanical/Flight.jpg) |
| Biped with integrated quad skates | Nine-tailed red panda | Amp Cruiser octocopter |
| 1,000 mm tall · 28 axes · 28 routines | 4 paws · 32 axes · 65 routines | 8 rotors · 16 axes · 13 routines |
| [Character sheet](Derby/design/Character.jpg) · [Guide](Derby/Guide.pdf) | [Character sheet](FoxyBot/design/Character.jpg) · [Guide](FoxyBot/Guide.pdf) | [Hatch view](images/Riff-Deck-Hatch.jpg) · [Guide](Riff-Deck/Guide.pdf) |
| [Console](Derby/Console.html) · [STEP](Derby/mechanical/Derby.step) | [Console](FoxyBot/Console.html) · [STEP](FoxyBot/mechanical/FoxyBot.step) | [Console](Riff-Deck/Console.html) · [STEP](Riff-Deck/mechanical/Riff-Deck.step) |

## The Invitation

A radio signal brings the city to the waterfront. Riff Jester takes the mic. The last invitation is yours.

[**Read the illustrated storyboard**](docs/launch/print/Signal.pdf) · [Operator fieldbook](docs/launch/print/Fieldbook.pdf) · [Workshop book](docs/launch/print/Workshop.pdf) · [Production notes and artwork](docs/launch/README.md)

The [24-shot plan](docs/launch/Storyboard.md) ends where the viewer takes control. The film and combined player are planned for a later session. Try the three individual consoles above today.

## The Singularity

[Set up the radio and keys](singularity/README.md) · [C++ implementation](singularity/src/) · [Verification](singularity/tests/)

Open **Tools → The Singularity → Create key pair** on the paired Linux console. Send a private message, voice note, file, video clip or slow-scan picture to a verified peer. The default route is the integrated **RF-03**. A local KISS modem is optional. IP fallback requires both a configured peer and approval on the message.

The station runs independently of wallet enrollment. For this branch, the station guide supersedes the older radio instructions in printed guides. The offline HTML and Windows simulator do not run the station.

## Character sheets

| [Derby on the rooftop rink](Derby/design/Character.jpg) | [FoxyBot in the mountain forest](FoxyBot/design/Character.jpg) |
| --- | --- |
| ![Derby turnaround with two axle skate detail](Derby/design/Character.jpg) | ![FoxyBot in the eastern Himalayas and southwestern China with a nine-tail rear view](FoxyBot/design/Character.jpg) |

Derby wears the blue Cyber Nation racing emblem. FoxyBot wears the rust, amber and cream version. Both badges use the robot and crossed flags supplied by Cyber Nation State, Incorporated.

Save a console with GitHub’s **Download raw file** button and open it locally. In **Manual**, try Derby’s **Two-step** or choose **Rear** and **Fan wave** on FoxyBot. Drag to orbit. Select **Sheet** for the full reference.

[Download the image collection](https://raw.githubusercontent.com/cybernationstate/BYOBOTS/main/images/BYOBOTS-Images.zip) · [Individual files](images/README.md) · [Controller changes and migration](docs/Ground-models.md)

## BotCoin on BotChain

Derby, FoxyBot and Riff-Deck can exchange **BotCoin** on **BotChain**, an independent C++20 ledger for an enrolled robot fleet. Use the paired mobile wallet to approve payments. The robots verify and sign blocks over the onboard RF-03, a local KISS modem or IP. A pair can reach consensus entirely over the data radio.

[Install the validator and pair a wallet](botchain/README.md) · [Network and radio setup](botchain/README.md#connect-the-fleet) · [Security assessment scope](botchain/SECURITY.md)

This is a test network with no real-money value or independent certification. The Linux host supports an optional paired wallet. The standalone HTML runs offline without a wallet.

## Run offline

Download the desired `Console.html` and open it in a current browser with WebGL 2. All three pages are self-contained. To run the native host or inspect the restored packages, clone this repository and restore the files with Python 3.9 or newer.

```sh
git clone --branch feature/the-singularity https://github.com/cybernationstate/BYOBOTS.git
cd BYOBOTS
python3 restore.py
```

On Windows, use `py -3 restore.py`. To restore one product, append its exact directory name, for example `python3 restore.py FoxyBot`. The restore requires no network connection. It reads the [package index](packages/index.json), verifies each part, installs the shared model weights, executables and geometry into the product folders and checks each product manifest. Identical local files are skipped. The renamed hosts install alongside any previous binaries. If a destination file differs, restoration stops to protect local changes. Use `python3 restore.py --check` to verify a restored checkout.

Run `sh Riff-Deck/run.sh` on Linux x86-64 or open `Riff-Deck\Start.cmd` on Windows x64. Substitute either other product name to launch it. Linux was tested. The cross-built Windows application remains untested. For installation, phone pairing and troubleshooting see the product guides.

## Watch the bottom hatch

To try Riff-Deck’s prize exercise, open **Tools → Prize hatch**, issue a QR ticket while stopped on the ground and scan its saved image. Switch to Manual, return to the hatch panel and choose **Hover over mat**. Check the simulated area is clear and select **Open bottom hatch once**. The underside view follows the packet while the aircraft holds its height.

![Simulated QR redemption and bottom release at 0.70 m](images/Riff-Deck-Hatch.jpg)

## Build the native host

From this directory on Linux with a C++20 compiler, CMake 3.20 or later and OpenSSL 3.5 or newer development headers, run the following. Set `product` to any directory above.

```sh
product=Riff-Deck
cmake -S "$product" -B "build/$product" -DBYOBOTS_BOTCHAIN=ON -DCMAKE_BUILD_TYPE=Release
cmake --build "build/$product" --parallel 2
ctest --test-dir "build/$product" --output-on-failure
"./build/$product/byobots" --root "$product" --self-test
"./build/$product/byobots" --root "$product" --replay
"./build/$product/byobots" --root "$product"
```

For the paired console, open the complete address printed by the host. Keep the pairing key private. Stop the server with Ctrl+C.

## Scope

These are engineering simulations. The software does not actuate a physical robot, pilot an aircraft or dispense a real payload. Review each product’s `docs/Coverage.md` for the specific behaviors tested and `docs/Build.md` for ROS 2 and platform details.

## Inside the packages

- [Motion and coverage](Riff-Deck/docs/Coverage.md) records 50 scoped behavior checks. The integration does not reproduce every feature of every upstream project.
- [Model inventory](Derby/docs/Models.md) describes the XTiny research student, donor policies, offline inference and optional large downloads. The repository includes the installation scripts for Unsloth Q4_K_M and ComfyUI ACE Q4. The synthetic student tests do not establish human brain control.
- [Radio design](FoxyBot/docs/Radio.md) describes the shared PCB design and 24,693 records from 144 files. The database includes closed, private and off-air listings. Offline tests run in loopback. The native station prioritizes the onboard serial link. Listing a channel grants no permission to transmit.
- [R4 build and model checks](docs/Ground-models.md) cover the updated console, radio labels, pose controls and CAD. Prior ground-product drawings and source bundles remain in each product’s `archive/r3/` directory for provenance. Riff-Deck retains its original airframe.
- The STEP models are concept assemblies. The measured standing height and counts refer to the neutral pose. Dynamic balance, structural suitability, heat dissipation and safe physical operation require separate validation.

## Project identity

The [BYOBOTS wordmark and usage notes](brand/) cover all three products. The Cyber Nation racing crest identifies the maker. Derby uses the original colors, and FoxyBot uses copper and cream.

## Terms

Retain the repository’s [Apache 2.0 license](LICENSE) and individual third-party notices. Hardware references, models, station data, trademarks and motion assets have separate provenance and terms. See each product’s `third_party/`, `vendor/`, `bin/ros/licenses/` after restoration, and [XTiny model card](Derby/models/xtiny/README.md). Check applicable rights before reuse or redistribution.
