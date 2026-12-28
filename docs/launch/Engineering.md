# Engineering • Follow a command

[Launch library](README.md) / [Workshop edition](print/Workshop.pdf) / [50 example checks](Checks.md)

![The three workshop robots recognize the same signal](art/03-crossing.jpg)

**First experiment** — Run a motion in a local browser, then compare the native catalog. Both use the product's profile and frame ordering. Model results, radio drafts and wallet approvals are separate from manual motion.

## Environment and tools

| Workstream | Required tools | Purpose |
| --- | --- | --- |
| Native control | Linux x86-64, C++20, CMake ≥ 3.20, Git, Python ≥ 3.9, OpenSSL ≥ 3.5 with development headers for the station | Build the host, run CTest and load the matching release data. The existing Linux reference used GCC 14. |
| ROS 2 | Sourced Jazzy, ament_cmake, rclcpp, geometry_msgs, sensor_msgs and std_msgs | Build and inspect the shared Hub. Use a separate ROS_DOMAIN_ID per product. |
| Web | Recent Chromium or Firefox with WebGL 2, WebAssembly and gzip decompression. Zig for the freestanding rebuild. Python Playwright for phone tests. | Test the actual offline file and the secure served variant independently. |
| Mechanical | Per-product requirements-cad.txt in an isolated Python environment, CadQuery 2.7.0 on ground designs, STEP viewer, DXF tools and Blender for review | Regenerate solids, pivots and visualizations. Use different working copies for new variants. |
| Electronics | KiCad 10.0.8 reference toolchain with kicad-cli, independent Gerber viewer, optical inspection and continuity instruments | Replot and inspect the RF-03. Review board revision before any fabrication. |
| Logic | Arduino tooling for the SAMD21 Nano 33 IoT indication example. Verilator, Yosys and nextpnr-ice40 with UP5K SG48 support for the guard | Reproduce logic observations and timing evidence. No independent emergency function is certified. |
| ML research | CPU ONNX runtime, GGUF-enabled host for optional local text, isolated Python research dependencies for refitting | Use [Lab](Lab.md) before installing large weights or proposing inference changes. |

## Build and prove one revision

Start in the repository root. Use all three product folders for release verification. A complete checkout is needed for sibling modules. Avoid placing credentials or state under build folders.

```sh
python3 restore.py
python3 restore.py --check
for p in Derby FoxyBot Riff-Deck; do
  cmake -S "$p" -B "build/$p" -DCMAKE_BUILD_TYPE=Release -DBYOBOTS_BOTCHAIN=ON
  cmake --build "build/$p" --parallel 2
  ctest --test-dir "build/$p" --output-on-failure
  "build/$p/byobots" --root "$p" --replay
  python3 "$p/tests/menu.py"
  python3 "$p/scripts/banks.py" --check
done
```

For a sourced ROS environment add `-DBYOBOTS_ROS2=ON`. To exercise the GGUF backend and full fixtures use `-DBYOBOTS_GGUF=ON -DBYOBOTS_RELEASE_TESTS=ON`. With the restored binary try `sh Derby/ros.sh --smoke` and then `sh Derby/ros.sh --console`. Stop any other host on that port first.

Cross-platform status and examples are in [Build](../../Derby/docs/Build.md). Windows x64 is cross-built and unverified. A native macOS ARM64 bring-up requires an appropriate inference loader and libraries. Treat a TLS-disabled build as local only. Do not connect it to a phone network.

## Follow a frame

1. [Console](../../Derby/web/console.js) creates a pilot ID, reads the product deck and selects the current mode. Browser-only operation steps the embedded kernel. With the paired app, requests go to the native host.
2. [Runtime](../../Derby/src/runtime.hpp) dispatches operations. The [motion kernel](../../Derby/src/core.hpp) stores a finite channel vector in [−1, 1]. Stop, Manual and Patrol correspond to 0, 1 and 2. A manual vector replaces the active pattern. A client refreshes every 100 ms and treats a 400 ms control lapse as stopped. Use valid step sizes in (0, 0.1] seconds.
3. [Browser exports](../../Derby/src/browser.cpp) are reset, arm, input, beat, step and value. The freestanding kernel imports math from env. Read [the actual packing code](../../Derby/scripts/pack.py) for product configuration, compressed art, embedded data and local libraries. [Scene transforms](../../Derby/web/scene.js) convert motion to visible parts.
4. [Server](../../Derby/src/server.cpp) supplies the authenticated control and camera paths. Its paired station uses [the station API](../../singularity/src/station.cpp). Keep secret keys outside the repository and never forward a pilot token or full URL to an agent.

## Native, ROS and MCP contracts

| Interface | Call | Use and check |
| --- | --- | --- |
| CLI | `sh Derby/run.sh --help`, `--self-test`, `--replay` or `--job FILE` | Inspect available flags, test the runtime, replay expected examples or submit one JSON request. A new CLI invocation does not preserve a control lease. |
| HTTP | POST /control with JSON, bearer from the running session, stable X-Pilot and increasing seq | A single supervising client refreshes input. Match the server origin. Exercise two-pilot rejection with tests/network.py. |
| MCP | Start `sh Derby/run.sh --mcp` for line-delimited JSON-RPC, or use the shared authenticated /mcp endpoint | Initialize, send notifications/initialized, ping and tools/list, then tools/call. Use a supervisor for timing. There is no unattended model control loop in this guide. |
| Read tools | state and catalog | Inspect current status and allowed pattern IDs before making a request. |
| Motion tools | manual, frame, pattern, heartbeat and stop | Claim Manual. Use a matching ID or a complete profile-width axes vector. Keep a deterministic heartbeat and issue Stop in a finally block. |
| Route tools | patrol and path | Compare the default tour with at most 64 local metre triples. Keep x and y within ±50 and height in 0–12. Use a fresh Manual claim when reclaiming control. |
| Advisory tools | infer, cue, skill and radio | Run known local probes, preview eligible cues, inspect conversion output or suggest a draft. Keep operator review. Payment keys and hatch release are outside this MCP tool list. |
| ROS commands | /byobots/command as std_msgs/String, /byobots/cmd_vel as geometry_msgs/Twist | JSON operations or normalized x, negative y, negative yaw and z into channels 0–3. Check the resulting profile meaning before integration. |
| ROS named axes | /byobots/axes as sensor_msgs/JointState | Use exact names in [Axes](Axes.md) with normalized positions. Unspecified entries start at zero. Unknown names or mismatched lengths are rejected. |
| ROS observations | /byobots/status, /byobots/normalized_output and /byobots/botchain/status | Monitor replies, JointState values and public ledger health. Never transport wallet secrets. |

### Read-only examples

```sh
printf '%s\n' '{"op":"catalog"}' > build/catalog.json
sh Derby/run.sh --job "$PWD/build/catalog.json"
sh Derby/run.sh --job assets/receiver.json
```

The wrapper changes directory to the selected product. Pass absolute paths for files outside it. For an isolated MCP client submit these lines in order and check each result. Select only tools advertised by the running build.

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"local-review","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"state","arguments":{}}}
```

## Extend without changing the current products

- In a separate checkout run `sh scripts/wasm.sh` and `python3 scripts/pack.py` **inside** the chosen product. Compare the regenerated controls with the [motion list](Motions.md), replay cases and the served page. A locally changed release requires a new reviewed manifest.
- An imported arithmetic module must be smaller than 256 KiB, have no imports and export `exercise(i32) → i32`. The low byte is operand A, bits 8–15 are B and bits 16–23 are A×B. Probe all indices 0–120. See [math.wat](../../Derby/assets/math.wat). Test only reviewed modules.
- For a new vehicle extend initialization, count, bounds, state integration, manifest, axes, deck, joint transforms, views, help and tests together. Profile 3 offers a ten-input submersible mix in the native host. It has no dedicated web model. A CLI override alone cannot produce a working new chassis.
- A ground design change starts with `tools/layout.py` and `scripts/check_cad.py` followed by the choreography and viewer rebuild. Check [ground positions](../Ground-models.md). The Riff-Deck [tool directory](../../Riff-Deck/tools/) includes layout, size, gauge and hatch studies. Recheck envelope conflicts rather than copying existing pass reports.
- Run `sh logic/verify.sh` inside an isolated product copy for the guard's simulation, proof, synthesis and placement evidence. Examine the [guard](../../Derby/logic/guard.sv) and [indicator firmware](../../Derby/firmware/arduino/Derby/Derby.ino). The indicator's 115200 serial rate differs from the data carrier's 9600. This is a test interface, with no permission to power motion hardware.

For changes to the radio, run [station tests](../../singularity/README.md#build-and-verify) and [ledger tests](../../botchain/SECURITY.md). Compare generated assets against a known release, test an interrupted session, and retain a rollback build.
