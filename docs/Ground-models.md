# BYOBOTS · Derby and FoxyBot · R4

Each model has three views of the same design intent. The character sheet sets the palette, stance and markings. The STEP assembly fixes the neutral dimensions. The viewer uses vertices and joint pivots exported from those same CAD solids. Measurements below are from a fresh STEP import in CadQuery 2.7.0.

| Property | [Derby](../Derby/) | [FoxyBot](../FoxyBot/) |
| --- | --- | --- |
| Design reference | [Skate turnaround](../Derby/design/Character.jpg) | [Red panda turnaround](../FoxyBot/design/Character.jpg) |
| Neutral bounds, width × depth × height | 490 × 353 × 1,000 mm | 1,146.50 × 1,105.14 × 1,020.81 mm |
| Support | Two legs, four trucks and eight wheels | Four articulated legs and four paw pads |
| Distinctive motion | Hip, knee, ankle and two axles per skate | Common carrier and nine separate tail roots |
| Geometry report | [136 solids](../Derby/verification/step.json) | [209 solids](../FoxyBot/verification/step.json) |
| Profile and axis count | 0 · 28 | 1 · 32 |
| Mobile controls | [Skating](../Derby/design/Mobile.jpg) | [Tail fan](../FoxyBot/design/Mobile.jpg) |

## Reading the design

Derby’s standing height is 39.37 inches. The three-quarter skate detail on the sheet shows the front and back trucks. In the model, the hub centers sit 34 mm above the contact plane. Both trucks travel with the ankle. A counter-rotation keeps the sole level as the two 170 mm leg links flex. The wheel motion uses a 34 mm rolling radius and a nominal speed of 0.82 m/s at full command. This is a kinematic animation. Wheel slip, toe-stop loads, contact forces and dynamic balance need a physical model and bench testing.

FoxyBot’s rounded ears, pale brows, dark tear markings and ringed tails follow the red panda palette. The nine-tail fan is a fictional design feature. The backdrop evokes the eastern Himalayas and southwestern China. In [Rear](../FoxyBot/design/Rear.jpg), the center tail is number five. The four roots on each side follow 19-degree intervals. The fan tilts and sweeps together while each tail can flex about its own root.

The Cyber Nation State, Incorporated crest appears in both console headers and on the chest. Derby retains the original blue and gold [badge](../Derby/design/CyberNation.jpg). FoxyBot uses a [red-panda colorway](../FoxyBot/design/CyberNation.jpg). The decal is part of the viewer. The STEP model has a round seat for it.

Both assemblies reserve a 323 × 140 × 56 mm graphics card volume, with a vertical orientation in Derby and a horizontal orientation in FoxyBot. The shells are overlapping design surfaces. Static dimensions alone cannot establish a manufacturable enclosure. Before building, validate mass properties, mounting, cable bends, thermal paths, joint sweeps, fall clearance and tail interference.

## Controller changes

The C++20 controller, its WebAssembly build and the optional ROS 2 bridge share the same axis order. Rebuild older clients that send fixed-width frames. Keep existing channel values and append zeroes for the additional axes. The named ROS 2 input topic is `/byobots/axes`. Use `/byobots/normalized_output` to inspect feedback.

| Profile | Zero-based command indices | Function |
| --- | --- | --- |
| Derby | 17–20 and 21 | Left front, right front, left rear and right rear axle drive, then override |
| Derby | 22–24 and 25–27 | Left and right stride, knee lift and skate yaw. Explicit foot commands override the cruise stride |
| FoxyBot | 6 and 9 | Sweep and lift the common fan |
| FoxyBot | 22 | Lock body travel to pose the legs |
| FoxyBot | 23–31 | Trim each tail, in rear-view order |
| Riff-Deck | 0–15 | Existing flight, camera and gear controls |

Select **Manual** before starting a pattern. The menu adds `rink-step`, `slalom` and `toe-jam` for Derby and `fan-wave` and `fan-bloom` for FoxyBot. Each routine lasts eight seconds at 20 frames per second. The clips use normalized targets and ease back to neutral. **Stop** clears commands. In **Autopilot** the manual buttons are disabled. The 400 ms command timeout remains active.

## Upgrade an installation

1. Stop the current host. Keep any private wallet directory outside the checkout. Use a fresh checkout or keep local changes backed up.
2. Run `python3 restore.py` in the repository root. It verifies the local chunks, restores models, and installs the updated hosts from `packages/hosts-r4.zip`. New host filenames keep previous installations separate. See [BYOBOTS upgrades](BYOBOTS.md) for the ROS topic changes and wallet locations.
3. Open the new product’s `Console.html` or run `sh Derby/run.sh` or `sh FoxyBot/run.sh`. For a new installation use the product-specific installer. The Linux builds require x86-64 and OpenSSL 3.5. Windows x64 was cross-compiled with Zig. Windows execution and macOS ARM64 remain untested.
4. For [BotChain](../botchain/README.md), retain the same instance label and state location. The launcher checks the former product path before creating an identity. If multiple paths exist it stops, preserving both. Keep only one host active for each wallet. The address format, profile numbers, balances and signing rules are unchanged.
5. Historical drawings, source snapshots and guides remain in `archive/r3/` in each ground product. The RF-03 schematic and silkscreen carry the current product names. The archived mechanical toolpaths do not describe these bodies.

## Verify the build

From the checkout root on Linux, after restoring the packages, run the following commands. For the optional ROS 2 tests, source Jazzy and add `-DBYOBOTS_ROS2=ON`. Use `-DBYOBOTS_GGUF=ON -DBYOBOTS_RELEASE_TESTS=ON` for the extended model tests. See each product’s `docs/Build.md` for CAD dependencies and viewer regeneration.

```sh
python3 restore.py --check
python3 .github/scripts/check_design.py
for d in Derby FoxyBot Riff-Deck; do
    cmake -S "$d" -B "build/$d" -DBYOBOTS_BOTCHAIN=ON
    cmake --build "build/$d" --parallel 2
    ctest --test-dir "build/$d" --output-on-failure
    python3 "$d/tests/menu.py"
done
python3 Derby/scripts/check_cad.py
python3 FoxyBot/scripts/check_cad.py
```

The automated checks cover model identity, motion dimensions, per-tail controls, skate articulation, wheel contacts in the neutral pose, embedded assets and controller behavior. The console runs a simulator. No physical robots, live radio transmitters or real funds were used.
