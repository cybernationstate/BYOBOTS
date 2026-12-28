# BYOBOTS · BotCoin on BotChain

**BotCoin is the currency. BotChain is the independent, permissioned blockchain for robots.** Each enrolled Derby, FoxyBot or Riff-Deck installation owns a wallet. The paired phone approves a payment. The robot signs it, a proposer assembles a block and the other robots check the block before voting.

This is a development network with no exchange value. It has a new genesis format, network identifier, peer protocol, address space and validation rules. There is no upstream blockchain daemon, RPC connection, peg, conversion, public-chain address support or migration of old wallets. Keep previous wallet directories separate. See the [security assessment scope](SECURITY.md) before testing. Independent certification is outstanding.

## Upgrading an existing installation

Keep the same data root and instance label for all three products. The launcher looks for the current and earlier state locations before starting. It reuses a single existing directory in place and stops on ambiguity. Read the [upgrade notes](../docs/BYOBOTS.md#keep-an-existing-wallet) before enrolling another robot.

## First run

Use Linux, CMake 3.20+, a C++20 compiler, make and the OpenSSL 3.5+ development package and default provider. The tests use Python 3.10+ and the OpenSSL CLI. Commands below start in the repository root. Use a clean BYOBOTS checkout.

```sh
cmake -S botchain -B build/validator -DCMAKE_BUILD_TYPE=Release
cmake --build build/validator --parallel 2
ctest --test-dir build/validator --output-on-failure
build/validator/botchaind --help
```

The standalone build uses the RF-03 headers and vendored JSON header in the repository. It needs no ROS installation, web service, inference engine or outside node. To try a **single-robot** wallet on a separate development instance, use the launcher below.

```sh
BC_INSTANCE=solo sh botchain/run.sh Derby
```

Open the complete private URL printed locally. Select **Tools → BotCoin wallet**. Enter the 32-character owner code from the file named at startup. Create a unique passphrase of at least 12 characters and no more than 256 UTF-8 bytes. A single-robot wallet creates its own isolated genesis. It cannot join a different chain. For payments between robots, set up a separate fleet as described below.

## Enroll robots

1. Create a private directory on each robot. Use a fresh installation label for each physical unit. Stop any existing process using that state directory.
2. Run `botchaind enroll` on each robot. It prompts locally for a passphrase. Keep the spending vault and online validator key on that robot. Send only its public `robot.card` to the operator assembling the roster. Compare the printed card fingerprint through a separate trusted channel.
3. Assemble a single genesis file with the approved cards in order. The first card is the proposer and receives the initial 1,000 test BotCoin. The order and creation time determine the chain ID. Distribute the same file to each member and verify its SHA-256 against the printed ID before first use.

For a local three-robot exercise, these commands do all three enrollments on one machine. In the loop, each enrollment prompts for its own wallet passphrase.

```sh
export BC_INSTANCE=fleet
export FLEET="${XDG_DATA_HOME:-$HOME/.local/share}/byobots/botchain"
umask 077
mkdir -p "$FLEET"
for robot in Derby FoxyBot Riff-Deck; do
  build/validator/botchaind enroll "$robot" "$FLEET/$robot-fleet"
done
build/validator/botchaind genesis "$FLEET/genesis.bin" \
  "$FLEET/Derby-fleet/robot.card" \
  "$FLEET/FoxyBot-fleet/robot.card" \
  "$FLEET/Riff-Deck-fleet/robot.card"
sha256sum "$FLEET/genesis.bin"
```

Every host pins the approved genesis as `network.bin` on its first network start. A device with a different installation ID, profile, certificate, card or wallet is rejected. A robot here means a provisioned software identity. The design does not prove that a physical chassis is present. Any roster change requires a new development network.

## Connect the fleet

### IP or Internet

In three terminals, set the same `BC_INSTANCE` and `FLEET` variables used above. Start one command per terminal.

```sh
sh botchain/run.sh Derby --network "$FLEET/genesis.bin" \
  --peer-bind 127.0.0.1 --peer-port 29550

sh botchain/run.sh FoxyBot --network "$FLEET/genesis.bin" \
  --peer-host 127.0.0.1 --peer-port 29550

sh botchain/run.sh Riff-Deck --network "$FLEET/genesis.bin" \
  --peer-host 127.0.0.1 --peer-port 29550
```

For routed IP or Internet links, bind the proposer to an IPv4 address it owns and configure each validator with the reachable IPv4 address or DNS name. Restrict network access to the fleet. NAT traversal and discovery are outside the node. The connection authenticates the enrolled certificate for the selected role. Keep clocks synchronized. Use the paired console on loopback or trusted LAN HTTPS only. Do not forward the console, ROS or modem ports to the Internet.

A robot can vote and synchronize without running the mobile service. Stop the wallet host for that robot before starting the same state with `build/validator/botchaind run FoxyBot "$FLEET/FoxyBot-fleet" --network "$FLEET/genesis.bin" --peer-host 127.0.0.1 --peer-port 29550`. Each directory has a single writer.

### RF-03 onboard UART

Use only an authorized private packet link suitable for encrypted data. The [board guide](../Derby/docs/Radio.md) covers the two-layer carrier, the independent receiver path, and the transparent point-to-point module on J1. Use the correct board profile, peer provisioning and regulated 3.3 V logic. The host uses 9600 8N1, no flow control. Confirm the setup on a conducted bench or simulator before energizing any radio. Serial write success does not establish RF delivery.

For a radio-only pair, enroll two robots, generate a **two-card** genesis, set `GENESIS` to its absolute path, and run one command per robot with the local TTY path. The mobile host and headless validator accept the same radio options.

```sh
sh botchain/run.sh Derby --network "$GENESIS" --modem "$TTY" \
  --bot-radio uart --allow-data-radio yes
sh botchain/run.sh FoxyBot --network "$GENESIS" --modem "$TTY" \
  --bot-radio uart --allow-data-radio yes
```

No IP peer is required. The operator still needs a local connection to the robot console. The shared reader separates SG1 station envelopes from BX1 validator frames. Plaintext UART chat is disabled. Radio transport sends encrypted synchronization traffic and acknowledgments automatically while enabled. Starting the node with the opt-in flag authorizes that data traffic. Stop the host and omit the radio options to disable it.

### Optional local KISS packet modem

The C++ packet codec shared with the native station handles KISS escaping and AX.25 UI addressing. This path uses a locally configured modem presenting a loopback KISS TCP port, independent of the RF-03 transparent UART. Choose the configured port and authorized endpoint identifiers. The following example uses shell variables for those values. Exchange source and destination on the other end.

```sh
sh botchain/run.sh Derby --network "$GENESIS" \
  --bot-radio kiss --kiss-port "$KISS_PORT" \
  --kiss-from "$LOCAL_ID" --kiss-to "$PEER_ID" --allow-data-radio yes
```

Port zero, direct UI frames and PID 0xF0 are supported. Each station ID contains one to six uppercase letters or digits and an optional SSID from 1 to 15. The TNC handles the physical modulation and frame check sequence. No gateway login or third-party station image is required. The configured link must permit these transmissions. Do not route these encrypted payments over amateur repeaters, APRS, an IGate or the onboard repeater list. In the US, see [47 CFR § 97.113](https://www.law.cornell.edu/cfr/text/47/97.113).

Radio transports use numbered fragments, retries and duplicate handling. The small frame checksum detects line corruption. End-to-end TLS authenticates the encrypted byte stream. A large transaction or block can take longer than one block interval at low radio rates. A timeout leaves an unconfirmed payment pending. Check the peer and transaction history before retrying.

## Send a payment

- Start from a stopped simulator. For ROS 2 Jazzy, source its environment and set `BYOBOTS_ROS2=ON` before running the launcher. ROS publishes only height, pending count, health and the network label at `byobots/botchain/status`. Use distinct ROS namespaces or domains for multiple hosts. The motion API, MCP and AI providers have no spending route.
- On a mobile device, use the served page. Set `--bind "$LAN_IP" --cert "$CERT" --key "$KEY"` with a certificate trusted for that exact IP. The default console ports are 8830, 8831 and 8832. Keep the URL private. For mobile access, use a browser that supports the required hybrid TLS group. See [The Singularity](../singularity/README.md) for transport settings.
- Open **Tools → BotCoin wallet**. A local owner code is required in addition to the normal controller pairing. A new pairing replaces the old one. Closing the panel, choosing **Lock wallet** or waiting five minutes ends the mobile session. A restart rotates the owner code.
- On FoxyBot, select **Receive → Reserve** and copy the address. On Derby, select **Send**, use the primary policy, paste the reserve address and enter 2. Check the destination robot, amount and fee. Enter the passphrase and approve within 60 seconds. The transaction ID acknowledges a queued spend. Use **Refresh** until the activity shows a block height.
- Send 1.25 from FoxyBot's reserve to Riff-Deck's primary address. A validator can use the automatic radio-first route or restrict submission to a configured link. The choice governs submission and persists with the pending transaction. When both are enabled, a follower gives the radio a 45-second head start and parks IP while authenticated radio is healthy, except for explicitly IP-routed transactions. The proposer can still serve IP-only members. A proposer queues its own payments locally.
- After the two confirmations, Derby has 997.99999000, FoxyBot has 0.74999000 and Riff-Deck has 1.25000000 BotCoin. Fees reduce outstanding supply. Available amounts exclude pending inputs. Do not resubmit after a timeout without checking activity first.

## Verify a chain offline

Stop the selected host or use a consistent snapshot. Copy only the public genesis and numbered blocks for an offline check. Neither command requires a wallet key.

```sh
build/validator/botchaind verify "$FLEET/genesis.bin" "$FLEET/Derby-fleet"
build/validator/botchaind balances "$FLEET/genesis.bin" "$FLEET/Derby-fleet"
```

The verifier reconstructs unspent outputs, verifies quorum proofs and transactions, and checks outstanding supply. Compare height and tip across robots using an independent copy of the expected tip. A valid older prefix is still internally consistent. Balances display public enrollment identifiers and addresses, so keep the output private.

See [protocol details, automated tests and evaluation handoff](SECURITY.md). This implementation is a native robot-ledger replacement. It deliberately has its own permissioned consensus, serialization and wallet. It provides no public cryptocurrency compatibility, general-purpose script engine, proof-of-work mining or asset bridge.
