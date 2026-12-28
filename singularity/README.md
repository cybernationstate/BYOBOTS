# The Singularity

A phone pairs with a BYOBOTS host. The robot holds the private keys, verifies its peer and moves encrypted packets over the onboard RF-03. Two configured robots can exchange mail without wallet enrollment, Internet access, an external radio, a cloud account or a ground station.

**Development build for Derby, FoxyBot and Riff-Deck.** This is a direct paired link. A configured radio destination and a trusted public key are both needed. Saving a contact does not reprogram the radio. The served Linux console includes the station. The standalone HTML simulator and the existing Windows application do not.

## Create your keys

On Linux x86-64 with OpenSSL 3.5 or later, run these commands from the repository root. Choose the product folder matching the robot. The restore step reads the local package archives.

```sh
python3 restore.py Derby
sh Derby/run.sh
```

1. Open the full pairing URL printed by the robot on the same machine. For a separate phone, use the HTTPS launch below. Keep the entire URL private. Its fragment gives the holder operator access.
2. Select **Tools → The Singularity → Create key pair**. One press creates a signing identity and an encryption subkey. The robot checks both, stores the private material locally and displays the primary fingerprint. No name, email, wallet seed or account registration is required. A second request cannot overwrite the identity.
3. **Share public key** copies or saves an ASCII-armored `.asc` certificate. Exchange public certificates in both directions. Never share the private state directory.
4. On **Keys**, enter a local name, paste or select the other robot's public key, then choose **Check public key**. Compare all 64 hexadecimal characters against the other robot's display in person or through a trusted independent channel. Only then confirm and press **Trust contact**.
5. Open **Send**, select the verified recipient and enter the message. Choose **Encrypt & send**. **Inbox** shows progress. Only a verified receipt from the intended recipient changes the result to **Delivered**. An unconfirmed message may still have arrived.

For a bench trial without a link, choose **Save encrypted letter instead**. Move the file to the other paired phone, select the sender on **Links**, paste its contents and open it. This path does not transmit.

### Protecting an identity

**The one-click default stores unencrypted private material on disk.** It relies on a private robot account, a 0700 directory and a 0600 key file. On a shared or fielded robot, enter a passphrase of 12–256 bytes before pressing the button and use encrypted storage. The host wraps protected state with scrypt and AES-256-GCM. Enter the passphrase after a restart. Stop the host to lock it. A missing key alongside existing contacts or history requires recovery.

The station API never returns secret key bytes. Entering a passphrase on a phone sends it to the host over the paired connection. A phone with the pairing URL can read messages and request operations while the station is unlocked. Protect both endpoints. Do not expose the operator web server on the Internet.

### Connect a phone

Use an IP address assigned to the robot on a private local network. Use a certificate trusted by the phone with that exact IP in its subject alternative names. Keep the TLS key separate from station and wallet keys. Supply absolute paths.

```sh
sh Derby/run.sh --bind "$LAN_IP" --cert "$CERT" --key "$KEY"
```

Open the printed HTTPS pairing URL on the phone. The host requires TLS 1.3 with X25519MLKEM768 for non-loopback console access. Phones offering only classical key exchange cannot pair. Plain HTTP is for the host's own 127.0.0.1 console. The TLS certificate is provisioned separately and may use a classical signature. The robot sees message contents. The phone-to-robot TLS link and robot-to-robot OpenPGP protection have separate trust boundaries.

## Radio and fallback setup

The [RF-03 wiring guide](../Derby/docs/Radio.md) describes the fitted peer module and antenna. Configure reciprocal peers in transparent mode at 9600 baud, 8N1. Give this dedicated UART the stable path `/dev/byobots-rf03`, or pass `--modem "$TTY"` for a different onboard path. No USB device scan or external gateway login occurs. An unavailable explicitly selected UART produces a startup error.

Radio data transmission stays off until an operator explicitly authorizes a suitable private link. Authorization also enables signed receipts. Keep the repeater directory separate. Do not send this encrypted traffic over public amateur packet infrastructure. US operators should review [47 CFR §97.113](https://www.law.cornell.edu/cfr/text/47/97.113) and the rules for the particular service, equipment and location.

```sh
# Append the radio options to the HTTPS launch for mobile operation.
sh Derby/run.sh --allow-data-radio yes

# Optional local modem alongside the onboard UART. Reverse IDs on the peer.
sh Derby/run.sh --allow-data-radio yes --sg-kiss-port 8100 --sg-from BOT01 --sg-to BOT02

# A local fallback test without RF. Start each command in its own terminal.
sh Derby/run.sh --sg-listen 127.0.0.1:19101 --sg-peer 127.0.0.1:19102
sh FoxyBot/run.sh --sg-listen 127.0.0.1:19102 --sg-peer 127.0.0.1:19101
```

| Automatic order | How it works | Receipt wait after the last frame |
| --- | --- | --- |
| 1 · RF-03 | Onboard UART, preferred when configured and authorized | 100 s |
| 2 · Local KISS | Optional loopback TCP port, direct AX.25 UI, port 0 and PID 0xF0 | 55 s |
| 3 · IP fallback | Connected UDP socket to one configured numeric IPv4 peer, only if checked for that message | 8 s |

Combine the options on both peers for automatic fallback. Each route must reach the same recipient. When a path fails or times out, the next authorized path receives the same ciphertext. **RF-03 only** and **Local KISS only** never select IP. With no authorized route the host refuses to send. Configuring UDP permits inbound packets and a receipt on that path for a verified incoming message.

The validator has separate configuration. Its BX1 frames share the onboard reader with SG1 station frames. If using both via KISS, provide distinct TCP ports. A wallet with a genesis and an authorized UART selects the UART unless a validator radio option overrides it. The validator's IP peer settings do not enable message fallback. See the [wallet guide](../botchain/README.md).

## Phone tools

| Tool | Result |
| --- | --- |
| Messages and packet mail | One-to-one text, bulletin, field form, weather, contact confirmation, log, signal report or telemetry. Text is limited to 4,096 UTF-8 bytes. |
| Station log | Filter authenticated messages by type and see traffic by link. The offline grid plots each contact's latest received shared coordinates and six-character locator. No map service or automatic location beacon. |
| File | Up to 128 KiB. The receiver saves a binary attachment. Received files never run automatically. |
| Voice note | Five-second microphone capture, 8 kHz mono, 8-bit samples. |
| Video clip | Four seconds, 16 frames at 64 × 48, four frames per second. The embedded C++ WebAssembly module packs and unpacks RGB332 pixels. The camera clip is silent. |
| Picture and slow-scan TV | 160 × 120 picture or 320 × 256 scan. The receiver can save a PNG or render a Martin M1 WAV locally at 96 kHz stereo, 24-bit. RF-03 carries encrypted digital image data. It does not key an analog audio transmitter. |
| Assisted drafts | The radio menu opens the private inbox and accepts local model drafts or MCP proposals. If a model reply is unavailable, it offers a labeled status template. The operator edits the draft, chooses a contact and decides whether to send it. Incoming text cannot issue motion, wallet or shell commands. |

Allow minutes for pictures and clips over serial. Capture requires browser permissions. Closing the panel releases active capture devices.

## Backup and recovery

Stop the station first. The default directory is `$XDG_DATA_HOME/byobots/stations/PRODUCT` or `$HOME/.local/share/byobots/stations/PRODUCT`. With a wallet directory it is the `station` subdirectory. An explicit `--station-dir` takes precedence. Use an absolute directory outside the checkout, unique to the physical robot. Two robots of one model on the same computer need separate directories and ports.

```sh
tool=Derby/bin/linux/byobots-pgp
station="${XDG_DATA_HOME:-$HOME/.local/share}/byobots/stations/Derby"
"$tool" public "$station" > "$station/robot-public.asc"
"$tool" inspect "$station/robot-public.asc"
"$tool" protect "$station"
"$tool" backup "$station" "${BACKUP_DIR:?set a private backup directory}/robot.sgbackup"
"$tool" restore "${EMPTY_PRIVATE_DIR:?set a new recovery path}" "$BACKUP_DIR/robot.sgbackup"
```

The command prompts in a terminal. It never takes a passphrase as an argument. Backups contain the encrypted station identity only. Back up the rest of the directory separately on private storage for contacts and encrypted history. Restore rejects an existing key. Verify the recovered primary fingerprint before resuming. Re-exporting the same certificate can produce different salted signatures. Compare the fingerprint. Forgetting a contact stops local queued deliveries and hides its messages. It cannot recall previously transmitted data or revoke keys on other robots.

The CLI also supports `init DIR`, `sign DIR`, `verify PUBLIC.asc SIGNATURE.asc`, `seal DIR PEER.asc` and `open DIR PEER.asc`. Document operations use stdin and stdout. Local secret storage is a BYOBOTS format, separate from an armored public certificate.

## Security and interoperability

The C++ implementation in [openpgp.hpp](src/openpgp.hpp) uses OpenSSL EVP for cryptographic primitives. See [RFC 9580](https://www.rfc-editor.org/rfc/rfc9580.html) and [RFC 9980](https://www.rfc-editor.org/rfc/rfc9980.html). Select profiles under **Key settings** before creation.

| OpenPGP ID | Purpose | Selection |
| --- | --- | --- |
| 30 | ML-DSA-65 + Ed25519, both required | Default signing key |
| 31 | ML-DSA-87 + Ed448, both required | Optional |
| 32, 33, 34 | SLH-DSA-SHAKE-128s, 128f, 256s respectively | Optional standalone signatures |
| 35 | ML-KEM-768 + X25519 | Default encryption subkey |
| 36 | ML-KEM-1024 + X448 | Optional encryption subkey |

Version 6 certificates contain a directly signed primary key and a signed encryption subkey binding. The composite KEM combines both secrets with SHA3-256 and wraps a fresh session key with AES-256 key wrap. The station emits chunked AES-256-GCM integrity-protected v2 packets and also reads the supported AES-256-OCB form. Each message has a signed sender, recipient, identifier, timestamp, type and payload. Both endpoints must already trust the corresponding public keys. There is no automatic key discovery, account recovery or forward secrecy for stored mail.

The sender fingerprint, traffic timing, lengths and addressing are visible. Contact aliases, public certificates and receipt indices remain local metadata. The last 48 incoming letters are retained as ciphertext. Duplicate suppression covers the most recent 2,048 sender/message IDs. Incoming timestamps may be up to seven days old or ten minutes ahead. Keep clocks aligned. A restart interrupts the in-memory outbound queue.

[Fragmentation](src/fragments.hpp) uses 192-byte pieces, one repair frame per group of up to eight, a 256 KiB wire cap, ten concurrent assemblies and a 20-minute expiry. One missing data piece per group is recoverable when the repair frame arrives. The short fragment identifier provides grouping only. The host verifies assembled OpenPGP messages before displaying or acknowledging them.

## Build and verify

Use the full checkout with CMake 3.20+, C++20 and OpenSSL 3.5+ on Linux. The network code uses existing in-tree HTTP and JSON headers. No external station distribution or OpenPGP CLI is needed. Rebuild the included media bytecode with a freestanding wasm32 compiler using `sh singularity/build-media.sh`.

```sh
cmake -S Derby -B build/station -DBYOBOTS_BOTCHAIN=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build/station --parallel 2
ctest --test-dir build/station --output-on-failure
python3 singularity/tests/keys.py build/station/byobots-pgp
python3 singularity/tests/tls.py build/station/byobots
python3 singularity/tests/links.py build/station/byobots
CHROMIUM_PATH=/usr/bin/chromium python3 singularity/tests/mobile.py build/station/byobots
python3 singularity/tests/rfc9980.py build/station/station_pgp_test /path/to/rfc9980.txt
```

The optional browser test needs Python Playwright and Chromium. It uses simulated capture devices. The last command accepts the [plain-text RFC](https://www.rfc-editor.org/rfc/rfc9980.txt) as a local fixture. It checks Appendix A.3's public certificate, detached signature, combiner with published intermediate values, session-key unwrap, protected data and embedded signature. It does not exercise decapsulation using the published secret key. The script also verifies the public certificates and detached signatures from A.4 through A.7. All seven algorithm IDs have local round-trip and rejection tests. See the [coverage inventory](COVERAGE.md).
