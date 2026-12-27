# RobotDoge for SSOTABOTS

**Development networks only. Never deposit real DOGE or enter an existing wallet seed.** The mobile console offers two distinct wallets. Each robot keeps its own state and signs locally on the host. There is no cloud account.

| Wallet | What runs | What the balance represents |
| --- | --- | --- |
| RobotDoge | New C++20 UTXO ledger, transaction validator, block producer or replica, peer transport and wallet inside the robot host | RDPQ test units on one private network. The first wallet on a new producer gets 1,000. |
| Dogecoin Core | Optional [Dogecoin Core v1.14.9](https://github.com/dogecoin/dogecoin/tree/v1.14.9) daemon and its standard wallet on loopback | Regtest DOGE on that individual machine. Conventional signatures and normal Core fees apply. |

The two ledgers do not exchange assets. [Dogecoin Core's network parameters](https://github.com/dogecoin/dogecoin/blob/v1.14.9/src/chainparams.cpp) disable mainnet SegWit. Mainnet nodes have no rule for these hybrid spends. The private implementation covers the payment path with its own serialization and chain ID. A full Dogecoin Core rewrite, mainnet synchronization, AuxPoW, fork choice, general script execution, bridging, public-network deployment and real-money custody are outside this implementation.

## Start one robot

Use a full repository checkout on Linux. The native host needs a C++20 compiler, CMake 3.20+, a build tool, threads and OpenSSL 3.5+ development files with the default provider. On Debian 13 install `g++ cmake make libssl-dev openssl`. From the repository root run one command per robot in a separate terminal.

```sh
sh robotdoge/run.sh Pip
sh robotdoge/run.sh Kabosu-P1G
sh robotdoge/run.sh Riff-Deck
```

With these defaults each host creates **its own independent test chain**. To send across robots, follow [Join three robots](#join-three-robots) before creating the receiving wallets. Existing R3 binaries, offline consoles and archived source snapshots do not contain this feature.

1. Open the complete private URL printed by the host. For a phone on a trusted LAN, run the launcher with `--bind "$LAN_IP" --cert "$SERVER_CERT" --key "$SERVER_KEY"`. Use an exact IP address and an HTTPS certificate trusted by the phone for that IP. Keep the pairing URL private. Default ports are 8830, 8831 and 8832.
2. With the simulator stopped, go to **Tools → Robot wallet**. Read `owner.code` locally at the path printed on startup. Enter the code for that robot. It changes on each restart. A new pairing replaces the previous wallet session.
3. Create a wallet with a unique passphrase of at least 12 characters and at most 256 UTF-8 bytes. Check the robot identifier before sending. The owner session lasts five minutes. Use **Lock** when finished.
4. Select **Receive** to copy a primary or reserve address. Select **Send**, choose a funded policy, paste the destination and enter the amount. Review the entire destination, policy, amount and fee. Confirm with the passphrase within 60 seconds.
5. A transaction ID acknowledges submission. Use **Refresh** to see a block height beside the entry. Pending inputs stay reserved until confirmed or superseded. A partial spend can temporarily reduce the available balance to zero while change is pending. If a request times out, inspect the history before submitting again.

State lives under `${XDG_DATA_HOME:-$HOME/.local/share}/ssotabots/<product>-<instance>` in a private directory outside the checkout. The default instance is `one`. For a second Pip use `RD_INSTANCE=two sh robotdoge/run.sh Pip --port 8840` and a different `RD_CORE_PORT` if running Core too. Use a separate directory for each installed robot. Pairing proves possession of local credentials and does not attest physical ownership.

## Join three robots

For a disposable demonstration use the [integration test](#verification). For a persistent local lab, provision a dedicated private certificate authority and one unique certificate and key per host. The producer certificate must cover the address in `--peer-host`. Replicas must present client certificates. The following loopback example uses absolute paths in `$LAB` and fresh instance names. It keeps the phone console and peer credentials separate.

```sh
export LAB="$HOME/robotdoge-lab"
RD_INSTANCE=lab sh robotdoge/run.sh Pip \
  --peer-bind 127.0.0.1 --peer-port 29550 --peer-ca "$LAB/ca.pem" \
  --peer-cert "$LAB/Pip.pem" --peer-key "$LAB/Pip.key"
```

Enroll Pip. Copy only its public `network.bin` from the Pip-lab state directory to `$LAB/network.bin` and compare its SHA-256 digest through a trusted channel. In another terminal set `LAB` as above. Run this once per receiver, changing `product` to `Riff-Deck` in the third terminal.

```sh
product=Kabosu-P1G
RD_INSTANCE=lab sh robotdoge/run.sh "$product" \
  --wallet-join "$LAB/network.bin" --peer-host 127.0.0.1 --peer-port 29550 \
  --peer-ca "$LAB/ca.pem" --peer-cert "$LAB/$product.pem" --peer-key "$LAB/$product.key"
```

Enroll each replica, then compare the chain identifiers displayed by the three hosts. Send 2 RDPQ from Pip to Kabosu's **reserve** address. After confirmation, send 1.25 from that reserve to Riff-Deck's primary address. Reuse the original network file and flags on each restart. A replica checks every block and retries pending submissions while connected. The producer must stay online for confirmations. A dedicated CA limits which certificates can use the peer port. For multiple machines use the producer's private address, restrict reachability and keep clocks synchronized.

## Optional Dogecoin Core wallet

The source submodule pins upstream commit `e0a1c157791544e818c901bd9341896965afbf9d` under its [MIT license](https://github.com/dogecoin/dogecoin/blob/v1.14.9/COPYING). Retrieve it with `git submodule update --init --depth 1 robotdoge/dogecoin`. To compile it separately, follow [the pinned build instructions](https://github.com/dogecoin/dogecoin/blob/v1.14.9/doc/build-unix.md) with wallet support enabled. Set `DOGECOIN_BIN` to the absolute directory containing both `dogecoind` and `dogecoin-cli`.

On Linux x86-64 the optional installer uses curl, GNU tar and sha256sum to obtain the official archive and check it against the SHA-256 pinned from the [release](https://github.com/dogecoin/dogecoin/releases/tag/v1.14.9). It also accepts a local archive as its sole argument. It does not install system services. Run the installer once, then start a host.

```sh
export DOGECOIN_BIN="$(sh robotdoge/install-core.sh)"
sh robotdoge/run.sh Pip
```

For later sessions the installed directory is `${XDG_DATA_HOME:-$HOME/.local/share}/ssotabots/dogecoin-1.14.9/bin`. The launcher isolates Core with no external peers. Its RPC listener is loopback-only, using ports 23551 through 23553 respectively, with cookie authentication and a regtest genesis check. The mobile panel exposes balance, receive and send. Use another terminal to generate spendable test funds for the default Pip, then refresh the Core panel.

```sh
base="${XDG_DATA_HOME:-$HOME/.local/share}/ssotabots"
"$base/dogecoin-1.14.9/bin/dogecoin-cli" -regtest \
  -datadir="$base/Pip-one/core" -rpcport=23551 generate 105
```

Run the same command with `generate 1` after a transfer for a confirmation. Core regtest and testnet may share address encodings. Only use addresses from your own regtest. Core holds its own keys in a separate test wallet. The mobile passphrase authorizes the host's request and does **not** encrypt Core's wallet.dat. Never use an existing data directory.

## Rules and trust model

- **Witness first.** The transaction ID hashes the base serialization. The witness ID covers the full transaction. Signed block headers commit to both ordered ID lists. The [BIP 141](https://bips.dev/141/) weight rule is `3 × base bytes + total bytes`, capped at 4,000,000 weight units with a 1,000,000-byte base limit. This charges one unit per witness byte and four per base byte. The private wire format is specific to this ledger.
- **Hashed outputs.** Each output carries a 32-byte SHA-256 commitment to the fixed hybrid program. Public keys appear in the spending witness. An `rdpq1-` address includes a network tag and checksum. Validation binds the entire genesis ID, all inputs and outputs, input index and spent output.
- **Two mandatory signatures.** The primary program requires secp256k1 ECDSA and [ML-DSA-44](https://csrc.nist.gov/pubs/fips/204/final). The separately funded reserve requires its own secp256k1 key and [SLH-DSA-SHA2-128s](https://csrc.nist.gov/pubs/fips/205/final). Both checks must pass. The fixed template includes CHECKSIG and private CHECKSIGPQVERIFY markers. A failed signature never triggers a downgrade. The reserve cannot recover primary outputs. Falcon is omitted because this design has no sub-1 KB signature requirement.
- **Peer encryption.** Mutual TLS 1.3 allows only X25519MLKEM768, combining X25519 and [ML-KEM-768](https://csrc.nist.gov/pubs/fips/203/final). Certificate authentication depends on the provisioned CA and keys. This rule covers RobotDoge peer links. The phone uses browser HTTPS and unmodified Core stays on loopback.
- **Block production.** One trusted producer signs nonempty blocks at least 60 seconds apart. It can censor or equivocate. There is no independent fork resolution. A transfer consumes up to 16 inputs, pays one destination with optional change and burns 0.00001000 RDPQ. The queue is bounded. The recent view shows up to 12 entries from pending and the last 12 blocks.
- **Local keys.** OpenSSL's C APIs provide randomness, hashing, signatures, key exchange, TLS, scrypt and AES-256-GCM. The spending vault authenticates the robot, network and policy commitments. The online block key remains unencrypted in the producer's private state. Protect the entire directory. With the host stopped, make an encrypted offline backup of that directory and keep the passphrase separately. Never copy a wallet to enroll a different robot. There is no password reset, hardware-backed storage, independent audit of this integration or claim of FIPS module validation.

## ROS 2 and native builds

With a sourced ROS 2 Jazzy environment, use `SOTA_ROS2=ON sh robotdoge/run.sh Pip`. The launcher runs `sota_ros --console`. The read-only `sota/robotdoge/status` topic publishes `std_msgs/msg/String` JSON once per second with network, height, pending count and health. Use a separate namespace or ROS domain per robot when monitoring multiple instances. ROS commands, MCP, AI providers and motion controllers do not expose enrollment, signing or wallet balances. The owner uses a separate authenticated HTTP route. The browser sends the passphrase to the robot for each signing operation, so trust the host and its console.

For a manual build, enable `-DSOTA_ROBOTDOGE=ON` with `-DSOTA_TLS=ON`. Launch the resulting `sota` with `--root Pip --wallet-dir "$PRIVATE_PATH"` from the repository root. The private path must be absolute. Hosts started without a wallet directory leave the feature inactive. Compile with `-DSOTA_ROBOTDOGE=OFF` to omit it. Wallet storage currently uses Linux file locking and permissions. macOS ARM64 and Windows x64 remain unsupported for this module.

## Verification

Run these commands from the repository root. The tests generate disposable identities and credentials. The three-node test waits for two real block intervals.

```sh
for p in Pip Kabosu-P1G Riff-Deck; do
  cmake -S "$p" -B "build/$p" -DSOTA_ROBOTDOGE=ON
  cmake --build "build/$p" --parallel 2
  ctest --test-dir "build/$p" --output-on-failure
done
python3 robotdoge/tests/swarm.py build/Pip/sota build/Kabosu-P1G/sota build/Riff-Deck/sota
```

Additional tests use Python 3.10+ and the indicated local dependencies.

```sh
# Playwright and a local Chromium binary
CHROMIUM_PATH=/usr/bin/chromium python3 robotdoge/tests/mobile.py build/Pip/sota build/Kabosu-P1G/sota build/Riff-Deck/sota
# Dogecoin Core v1.14.9
python3 robotdoge/tests/regtest.py build/Pip/sota "$DOGECOIN_BIN"
# ROS 2 Jazzy with rclpy
cmake -S Pip -B build/ros-Pip -DSOTA_ROBOTDOGE=ON -DSOTA_ROS2=ON
cmake --build build/ros-Pip --parallel 2
ctest --test-dir build/ros-Pip --output-on-failure
python3 robotdoge/tests/ros_status.py build/ros-Pip/sota_ros Pip
```

[OpenSSL](https://github.com/openssl/openssl/blob/openssl-3.5/LICENSE.txt) is an external Apache-2.0 dependency. The host uses the existing vendored HTTP and JSON headers and their original licenses. New SSOTABOTS code follows the [repository license](../LICENSE).
