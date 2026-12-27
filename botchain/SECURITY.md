# BotChain security assessment handoff

**Status — development use only. No independent assessment or certification has been issued.** This repository contains implementation tests and build evidence. A passing workflow does not establish certification. No money, production credentials or real customer records should enter this environment.

## Evaluation boundary

Evaluate the exact commit, compiler, linked libraries, target operating system, radio firmware, device provisioning process, mobile browser, network configuration and hardware together. One reference configuration uses three enrolled robots, a single designated proposer and a majority threshold of two. The same firmware can run a two-member network that needs both signatures. A single-member development chain offers no distributed assurance.

| Component | Scope and controls | Residual risk |
| --- | --- | --- |
| Genesis and identity | An operator selects up to 16 distinct, signed installation cards. Each card binds a robot profile, random installation ID, two payment commitments, validator key and transport certificate. Nodes pin the approved genesis at first use. | The operator must confirm the physical installation and card fingerprint. File credentials can be copied. There is no hardware identity attestation or in-place revocation. |
| BotCoin ownership | Every recipient must be in the genesis roster. All spent outputs must belong to the same robot. The optional change output must return to that robot. Values are unsigned integers with eight decimal places. | Public addresses, timed transfers and balances are linkable by fleet members. Data minimization still matters on a private network. |
| Wallet protection | OpenSSL scrypt with N=65536, r=8, p=1, random 16-byte salt and AES-256-GCM wraps the spending keys. The card hash binds the encrypted vault to its identity. The owner code rotates at startup. Approval is single use, with a 60-second window. | The host processes the passphrase. Online validator and TLS keys in the private wallet file are available without the spending passphrase. A compromised host or browser is outside the trust boundary. No hardware-backed vault or guaranteed erasure of every copy. |
| Agreement | A fixed proposer signs the candidate and persists it before publishing. Validators replay the candidate and save their vote before replying. Accepted blocks require the proposer and a strict majority of distinct enrolled signatures. | A malicious proposer could equivocate with disjoint followers. This is a trusted-proposer design without Byzantine fault tolerance, automatic leader election or fork repair. Loss of quorum stops finalization. A state rollback could undo the persisted vote lock. |
| Transport | TCP and both data radio paths use mutually authenticated TLS 1.3 with only X25519MLKEM768. Exact enrolled Ed25519 certificates and peer roles are checked. Radio reassembly runs before TLS verification. | The certificate identity is classical. Provisioned certificates expire after 730 days. No production rotation protocol, availability guarantee, protection from RF interference or operating authorization is provided. |
| Robot controls | The wallet has a separate HTTP route. Console credentials, exact origin, installation, pilot and wallet session must match. ROS receives only liveness, height, pending count and the network label. | The existing computer, Linux account and console are trusted. Network segmentation and independent robot safety interlocks remain necessary. |

## Ledger profile

- **Coin supply.** One initial 1,000 BotCoin output belongs to the first enrolled robot. Each transfer burns 0.00001000. There is no mining, conversion or external issuance. Up to 16 inputs and two outputs are supported. The wallet spends confirmed, unreserved outputs.
- **Witness.** Output locks contain a 32-byte SHA-256 commitment. The fixed spending template checks secp256k1 ECDSA and [ML-DSA-44](https://csrc.nist.gov/pubs/fips/204/final) for primary outputs. A separately funded reserve requires its own ECDSA key and [SLH-DSA-SHA2-128s](https://csrc.nist.gov/pubs/fips/205/final). Both signatures must verify. A failure never changes policy. Falcon is absent. The template markers are local to BotChain.
- **Serialization.** The transaction signature covers a domain tag, chain ID, inputs, outputs, input index and spent output. The transaction ID hashes base bytes. The witness ID hashes the complete record. Headers commit to both ordered lists. Block weight equals three times the base length plus full length. Limits are 1,000,000 base bytes, 4,000,000 weight units and 1,200 transactions. Only nonempty blocks are produced, at least 60 seconds apart. Clocks may be up to five seconds ahead during validation.
- **Transport permissions.** Radio requires explicit launch options. Each paired link transfers the same signed blocks and votes. The submit option controls where a pending payment is first relayed. It cannot hide confirmed data from other validators. The UART and KISS packet bridge has bounded frames and retries. Its short digest detects accidental transmission errors. The cryptographic channel is provided by OpenSSL TLS using [ML-KEM-768](https://csrc.nist.gov/pubs/fips/203/final) with X25519.
- **Recovery.** Restore the complete stopped state from an encrypted, trusted snapshot. Compare the tip with other enrolled devices before rejoining. Never run a backup alongside the original. The replay tool can validate a prefix but cannot prove that the newest blocks were supplied. A lost passphrase or lost private state has no recovery service.

## Reproduce the tests

From the repository root on Linux, install the build dependencies in the [setup guide](README.md), Python 3.10+ and OpenSSL CLI. Use Bash for the arrays below. No production device, funded wallet, station data or radio transmission is needed.

```bash
set -euo pipefail
for product in Derby FoxyBot Riff-Deck; do
  cmake -S "$product" -B "build/$product" -DBYOBOTS_BOTCHAIN=ON
  cmake --build "build/$product" --parallel 2
  ctest --test-dir "build/$product" --output-on-failure --output-junit "$PWD/build/$product/tests.xml"
done
hosts=(build/Derby/byobots build/FoxyBot/byobots build/Riff-Deck/byobots)
python3 botchain/tests/swarm.py "${hosts[@]}"
python3 botchain/tests/radio.py uart "${hosts[@]}"
python3 botchain/tests/radio.py kiss "${hosts[@]}"
python3 botchain/tests/offline.py build/Derby/byobots
python3 botchain/tests/evidence.py build/Derby > build/botchain-evidence.json
```

The two C++ suites check payment validation, key and signature requirements, nonmember rejection, block weight, quorum voting, vote safety on restart, replay, invalid state and packet framing. The integration tests compare the three tips after primary and reserve transfers. The radio tests drop and duplicate packets. The offline test requires an independent second process to vote via a pseudo-terminal, with no IP peer configuration. The tests do not use physical radios.

For a mobile browser check, install Playwright for Python and set the path of a compatible Chromium binary. For the ROS subscriber check, source ROS 2 Jazzy with rclpy. Repeat the ROS commands for each product.

```bash
CHROMIUM_PATH=/usr/bin/chromium python3 botchain/tests/mobile.py "${hosts[@]}"
product=Derby
cmake -S "$product" -B "build/ros-$product" -DBYOBOTS_ROS2=ON -DBYOBOTS_BOTCHAIN=ON
cmake --build "build/ros-$product" --parallel 2
ctest --test-dir "build/ros-$product" --output-on-failure
python3 botchain/tests/ros_status.py "build/ros-$product/byobots_ros" "$product"
```

The separate sanitizer job builds the standalone node with GCC address and undefined-behavior instrumentation and runs the ledger and quorum suites. To reproduce it in a runtime allowing LeakSanitizer, run the following.

```sh
cmake -S botchain -B build/standalone \
  -DCMAKE_CXX_FLAGS="-O0 -g0 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-pie" \
  -DCMAKE_EXE_LINKER_FLAGS="-no-pie"
cmake --build build/standalone --parallel 2
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 ctest --test-dir build/standalone --output-on-failure
```

## Independent review package

1. The sponsor selects an independent evaluator, target configuration, assurance scheme and security requirements. Ask the evaluator to confirm eligibility and scope before treating any scheme as applicable. For example, see the [Common Criteria evaluation process](https://www.cyber.gc.ca/en/tools-services/common-criteria). [NIST CMVP](https://csrc.nist.gov/projects/cryptographic-module-validation-program) concerns cryptographic modules. Using named algorithms confers no product certificate.
2. Supply the exact Git commit, public source, license notices, deployment diagram, applicable radio approvals, clean test devices, build fingerprints and test logs. The workflow's **botchain-build-evidence** artifact includes selected source and binary SHA-256 hashes, tool versions and passed suite names. Share no private wallets, operator codes, device credentials or customer data.
3. Independently reproduce builds and review the enrollment ceremony, finality assumptions, payment approval, key storage, backup restoration, radio link budget, interruption recovery, authorization and separation of motion from payments. Evaluate on actual hardware with authorized facilities. Record unmet requirements and remediation evidence against the tested revision.
4. Only an independent evaluator or certification body can issue a result. Record scheme, report reference, certificate scope, version, validated configuration, exclusions, dates and a verifiable registry link if issued. Until then, retain the development-only designation.

The local reference toolchain used GCC 14.2, CMake 3.31.6 and OpenSSL 3.5.10 for the native Linux build. ROS environments can supply another compatible OpenSSL build. The source tree contains nlohmann/json 3.12.0 and cpp-httplib 0.22.0 under MIT terms. [OpenSSL](https://openssl-library.org/source/license/) and the [new repository code](../LICENSE) use Apache-2.0 terms. No Windows x64 or macOS ARM64 validation is claimed.
