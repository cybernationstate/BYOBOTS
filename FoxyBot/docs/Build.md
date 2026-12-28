# BYOBOTS · Build and verification

[Station installation and activation](../../singularity/README.md) · C++20 on Linux with OpenSSL 3.5 or newer. Build the full checkout with BYOBOTS_BOTCHAIN enabled. Builds without the station are restricted to local control.


From the repository root, run `python3 restore.py FoxyBot` to validate and restore local packages. Run the remaining commands in `FoxyBot/`. The previous release is preserved in `archive/r3/`. Its scripts and dimensions are historical.

## Local C++ host

A release was tested with x86-64 Linux, g++ 14 and CMake. Use a recent 64-bit Linux userspace with OpenSSL 3.5 and a compatible C++ runtime. The prebuilt executable locates product.json above its own directory. Run a separately built host with --root pointing at the extracted product. The Linux host binds to loopback by default. To pair a phone on your trusted network, set `--bind` to the host LAN address and supply `--cert` and `--key` with private paths to a trusted TLS certificate and key. Keep all keys and the printed pairing fragment private.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
ctest --test-dir build --output-on-failure
./build/byobots --root . --self-test
```

Full ROS build in a sourced Jazzy environment containing ament_cmake, rclcpp, geometry_msgs, sensor_msgs and std_msgs, with OpenSSL development headers and the release data available

```sh
cmake -S . -B build-full -DBYOBOTS_ROS2=ON -DBYOBOTS_GGUF=ON -DBYOBOTS_RELEASE_TESTS=ON -DCMAKE_CXX_FLAGS="-O1 -DNDEBUG"
cmake --build build-full --parallel 2
ctest --test-dir build-full --output-on-failure
./build-full/byobots_ros --smoke
```

The release CTest build used the same switches with a local RoboStack prefix in CMAKE_PREFIX_PATH. The packaged Linux CLI host links its own CPU build of llama.cpp. The Windows x64 executable was cross-compiled with Zig 0.14.1 targeting x86_64-windows-gnu. Windows execution is untested. The packaged Windows build serves loopback only and omits direct GGUF, rigctld and physical serial. Its ONNX runtime is included. Build from a Visual Studio C++ 2022 x64 tools prompt with `cmake -S . -B build -A x64 -DBYOBOTS_TLS=OFF` then `cmake --build build --config Release` and `ctest --test-dir build -C Release`. For TLS use OpenSSL development files and enable BYOBOTS_TLS. Direct Qwen needs BYOBOTS_GGUF=ON. Verify platform support before use.

macOS ARM64 and Linux ARM64 are untested. Configure with `cmake -S . -B build -DBYOBOTS_TLS=OFF -DCMAKE_BUILD_TYPE=Release`, then build and run CTest as above. A native ONNX Runtime and matching loader path in src/ai.cpp are required for inference on other systems. The macOS port also needs the dylib loader path. The x86-64 executables do not run on a Pi. Full-size compute is intended for the ITX host. Pi, Arduino and FPGA locations are design provisions.

## Console and firmware

The packed HTML includes the native motion kernel compiled to WebAssembly, geometry, examples, games, font, Three.js, radio bank and, on Riff, QR reader and encoder. Use recent Chromium with WebGL 2 and gzip DecompressionStream. Rebuild with Zig 0.14.1 and the mesh dependencies in tools. `sh scripts/wasm.sh` then `python scripts/pack.py`. The exercise API takes an integer index and returns operand A, B and their product in the low three bytes. The worker accepts a local module under 256 KiB with the exercise export, no imports and a short lifetime. Game import is per session. No automatic installation from USB or arbitrary native code.

The current CAD source is `tools/layout.py`. Install the pinned dependencies from `requirements-cad.txt`. Regenerate the assembly and the exact mesh stream with the commands below. The script loads the selected product from `product.json`. The graphics and guide use the images under `design/`.

```sh
python3 tools/layout.py
python3 scripts/check_cad.py
python3 lab/choreography.py
sh scripts/wasm.sh
python3 scripts/pack.py
python3 tools/guide.py
```

A change to part groups or joint names requires a matching update in `web/scene.js`. Refresh model and phone screenshots after a visual change. Recheck the neutral pose, wheel contacts or paw count, and inspect the full motion range before any mechanical prototyping.

Regenerate the radio carrier with `sh scripts/plot.sh` under KiCad 10.0.8. Run `sh logic/verify.sh` with Verilator, Yosys and nextpnr-ice40 installed. The test used verilator-cli, yowasp-yosys and yowasp-nextpnr-ice40 through the VERILATOR, YOSYS and NEXTPNR settings. The iCE40 UP5K guard observes a two-stage synchronized heartbeat at 12 MHz with a 600,000-cycle deadline. The Arduino sketch and guard are bench inputs and indications. No motive power control, independently proven safety circuit, new ASIC, complete power board or device-specific motion bus is included.

## Test commands

```sh
./run.sh --self-test
./run.sh --replay
./run.sh --infer all
./run.sh --fit
./ros.sh --smoke
python3 tests/menu.py
python3 tests/weights_test.py
python3 tests/network.py
python3 tests/receiver.py
python3 tests/field.py
python3 scripts/banks.py --check
```

Field tests use a virtual serial pair and a loopback TCP fixture. Network tests use loopback, temporary certificates and a mock API. Keep ports 18545 and 18548 free. ROS middleware can warn about restricted network-interface enumeration in a container. The smoke test requires measured forward feedback followed by a stopped state. See verification for recorded results. CI on a fresh source-only checkout runs the portable subset.

## Controller contract

* The standalone application owns the simulation and starts without a ROS installation. `./ros.sh --console` runs both interfaces on a common C++ Hub. Run one host per product port. The ROS launch script limits discovery to localhost. Use separate ROS_DOMAIN_ID values when several robots share a host. Neither ROS nor ordinary HTTP carries a safety guarantee.
* Send JSON to /byobots/command as std_msgs/String, normalized geometry_msgs/Twist to /byobots/cmd_vel or named sensor_msgs/JointState to /byobots/axes. Twist maps forward, negative lateral, negative yaw and vertical to channels 0 through 3. Joint values are normalized, not physical radians. Omitted axes reset to zero. Read /byobots/status and /byobots/normalized_output at 20 Hz. The timer advances the synthetic state about every 10 ms. One pilot owns motion. The ownership label is separate for ROS, web, HTTP MCP and standard input. Stop takes priority, and an expired 400 ms lease or delayed tick stops the simulation. Do not use its instantaneous stop as a physical flight failsafe.
* Use `./run.sh --mcp` with a line-delimited JSON-RPC client for an isolated stdio process. For shared control use HTTP POST /mcp with Authorization Bearer from the host and a consistent X-Pilot identifier. This is a minimal request/response MCP tool server with initialize, ping, notifications, tools/list and tools/call. It has no streaming events, account system or OAuth. On /control, requests also include increasing seq numbers. Never expose the operator secret to untrusted clients. The HTTPS server checks browser origin, so use the exact configured address and port.
* Call catalog for permitted pattern IDs, manual to claim the simulator and pattern with id to play a sequence. Send heartbeat at 100 ms intervals while active. A frame with a full axes array in [−1,1] replaces a pattern. Patrol or path takes over until manual or stop. The path accepts up to 64 local metre triples. A single prompt-driven model will normally miss the heartbeat deadline. Use a deterministic supervised client when exercising motion. Do not bypass the watchdog.
* The API client reads `BYOBOTS_API_ORIGIN`, `BYOBOTS_API_MODEL` and `BYOBOTS_API_KEY` as a group. Set the endpoint and key together. If any new variable is present, the client ignores all legacy variables. With `./run.sh --ask "Describe the scene"` it sends only that text to an OpenAI-compatible /v1/chat/completions endpoint at the configured origin. Default is http://127.0.0.1:8080. Remote origins require HTTPS and a TLS-capable build. Results are advisory. No silent cloud fallback, camera upload, RF send or actuator call.
* To port, extend Bot initialization, channel count, state update and bounds in src/core.hpp. Supply matching arrays in assets/axes.json and assets/deck.json, then add a product manifest, rendering transforms, tests and size limits. Profile 3 offers a ten-input submersible mix for command-line experimentation. A new product still needs calibrated feedback, hardware drivers, independent power isolation, failure containment, risk assessment and validation. The HTML is baked for its listed product. A profile override does not create a new 3D console.
