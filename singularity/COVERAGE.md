# BYOBOTS communications coverage

This branch is a development release. The following distinctions matter before connecting a field robot. The Linux and ROS 2 builds use the same C++ station. The mobile view uses HTML and JavaScript for operator controls, the browser's camera and audio APIs, and C++ compiled to WebAssembly for picture and slow-scan processing.

| Area | Implemented and exercised | Remaining work |
| --- | --- | --- |
| RF-03 | Serial framing, separate validator and station queues, automatic route selection, signed delivery receipts, rejection of old cleartext chat. Pseudoterminal tests. | Physical board tests, antenna and power measurements, interference and coexistence testing with production firmware |
| Packet modem | KISS escaping, local TCP session and AX.25 UI addressing. Local emulation with encrypted messages and confirmations. | Connected AX.25 sessions, real modulation, unattended digipeaters and gateways |
| Private delivery | One configured next hop per path, verified contacts, bounded reassembly, recovery of one missing data fragment per stripe, replay suppression and optional directed UDP. | General mesh routing, NAT traversal, offline relay storage, multi-destination routing, cross-network discovery and congestion control |
| Position, weather, reports and log | Manual reports, explicit coordinate sharing, offline grid and filtering by message class. | Live external weather sources, satellite orbit tracking, automatic position networks, service-specific log uploads and public bulletins |
| Image transfer and audio | RGB332 photos, short video clips, recorded voice, Martin M1 WAV export and encrypted packet transfer. | Continuous calls, audio-to-image demodulation, compressed-sensing reconstruction, push-to-talk and interoperability with third-party analog or weak-signal equipment |
| Files, messages and forms | Direct encrypted letters, message templates, file transfer, signed receipts. | Public mail gateways, external form dialects, protocol-specific file relays and multi-user packet terminal services |
| Receivers | Existing local memory browser, receiver simulation and optional independent receive-only control. | Broadband SDR or multiband receiver hardware, vendor drivers, third-party firmware programming and online receiver aggregation |
| OpenPGP | A strict v6 single-recipient profile, IDs 30–36, public certificate import and export, armored letters and detached signatures, private backup and restore. | Legacy keyrings, arbitrary algorithms or packet layouts, multi-recipient encryption, trust graphs, smart cards, keyservers, revocation and expiration workflows, full external library and CLI compatibility |
| Operator link | Hybrid TLS key agreement required for non-loopback access, host identity from the supplied TLS certificate and bearer URL. | Independent enrollment of per-phone signing keys, PQ certificate rollout and hardware-backed custody |

The original [product inventory](../Derby/docs/Coverage.md) covers selected examples from 50 referenced projects. Those tests cannot establish full firmware, model, radio or service parity. Software alone does not add RF hardware capabilities. The active station uses no external distribution, remote probe, reference repository checkout, subprocess cryptography or external OpenPGP service. Existing runtime libraries, model licenses, source attribution and historical product archives remain. This work does not replace the OS, OpenSSL, browser, ROS or all existing model dependencies.

## Verification record

The full release build targeted Linux x86-64 and ROS 2 with the local toolchain and release model files. The following command template assumes a configured ROS environment.

```sh
cmake -S Derby -B build/release -DBYOBOTS_ROS2=ON -DBYOBOTS_GGUF=ON -DBYOBOTS_BOTCHAIN=ON -DBYOBOTS_RELEASE_TESTS=ON -DCMAKE_SKIP_RPATH=ON -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DCMAKE_C_FLAGS_RELEASE="-O1 -DNDEBUG"
cmake --build build/release --parallel 3
ctest --test-dir build/release --output-on-failure
python3 restore.py --check
for d in Derby FoxyBot Riff-Deck; do
  "$d/bin/linux/byobots" --root "$d" --replay
  python3 "$d/tests/field.py"
  python3 "$d/tests/menu.py"
  python3 "$d/scripts/banks.py" --check
done
```

The local full build passed 13 CTest cases, including the ROS topic loop, model smoke tests and station tests. The [additional station checks](README.md#build-and-verify) cover restart, tamper rejection, private-key backup, TLS negotiation, radio preference, IP opt-in, message exchange and simulated phone capture. Separate validator tests exercised two-block synchronization on emulated radio and IP and a radio-only vote. No live transmitter was used. Mobile testing used a Chromium phone viewport. Physical phones, the production PCB, Windows and macOS station builds, unrelated OpenPGP clients and an independent security assessment remain unverified.
