# From the radio dial to the inbox

[Launch library](README.md) / [Installation](Installation.md) / [Station commands and recovery](../../singularity/README.md)

![The same radio symbol reaches three lunar districts](art/01-wave.jpg)

The invitation in the film is fictional. To try its simplest real counterpart, use two test hosts and send “We saved you a spot.” Start with the offline letter exercise. **Never share a private key, pairing link, owner code or wallet directory.**

## Read a channel

1. Stop motion. Open **Tools → Radio**. Search `#24693` or a place, frequency, mode or callsign. Use service and access filters, then Previous and Next. The bank holds 24,693 records assembled from 144 JSON files. These are stored listings and can be stale.
2. Select A and a result, then **Store in virtual VFO**. Repeat with B and a second result. Compare the receiver output frequency with the separate input, access tones, mode and status. Selections last for this process. Recall does not transmit, change the packet peer or write hardware memory.
3. Use **Run receiver test** with a compatible host. Compare USB, LSB, CW and NBFM, the 2.4 kHz, 1.8 kHz, 500 Hz and 250 Hz choices, slow, fast or disabled AGC and the 20 dB pad. Change passband offset, RIT or notch one at a time. This is a signal-processing example. Bandwidth and gain comparisons help explain receiver behavior.
4. For independent receive hardware, the optional local receiver bridge uses `--rx-port 4532`. Only use a compatible, independently transmit-inhibited device. Choose **Tune RX and check frequency** and verify exact readback. Set the mode on the actual receiver. A mismatch is a failed check. See the [board notes](../../Derby/docs/Radio.md).

## Create and verify identities

Open **Tools → The Singularity** in the Linux-served console. Optional **Key settings** changes the OpenPGP v6 signing and encryption profiles. Defaults are composite ID 30 and hybrid ID 35. See [profile choices](../../singularity/README.md#security-and-interoperability) for IDs 30–36.

1. **Create key pair** creates both keys in one action. First enter a 12–256 byte passphrase for encrypted storage. Without one, the private file relies on the robot account's permissions and is unencrypted on disk. Unlock after restart if protected. This station has no password recovery.
2. On each robot choose **Keys → Share public key** and save the public .asc or copy it. In the other console enter a local alias, load the certificate and choose **Check public key**. Compare all 64 fingerprint characters using a trusted independent channel. The comic's diamonds are only a mnemonic. Never trust matching colors or a short suffix.
3. Confirm the comparison and **Trust contact** on both. A mismatch means stop and verify again. Use **Forget contact** to stop future local use. This cannot revoke a remote copy or retract delivered mail.
4. Use **Send** and save an encrypted letter instead of sending. Move that .asc to the other console. Under **Links** choose the known sender, paste the encrypted letter and open it. Read the result in **Inbox**. This rehearses recipient and sender checks with no transmitter.
5. Stop the host before using **byobots-pgp** for protected backup or recovery. Its commands are init, public, inspect, sign, verify, seal, open, protect, backup and restore. Use the [tested sequence](../../singularity/README.md#backup-and-recovery) and a new empty restore path. Back up contacts and encrypted history separately. Confirm the full restored fingerprint.

## Send one message

Choose a trusted contact and **Format**, then **Route**. Automatic prefers configured RF-03 serial, then optional local KISS. An explicitly selected radio path restricts the route. For IP fallback, both endpoints must be configured and each automatic outgoing message needs permission. A configured IP endpoint can still accept incoming packets and return receipts. Approving a contact does not set radio addresses.

The default onboard device path is `/dev/byobots-rf03`. Use `--modem "$TTY"` for another dedicated on-board UART. Radio transmission stays disabled until an operator authorizes an appropriate private link with `--allow-data-radio yes`. Do not put encrypted traffic on public amateur repeaters. Review [service restrictions](https://www.law.cornell.edu/cfr/text/47/97.113) and applicable local rules first. The [link setup examples](../../singularity/README.md#radio-and-fallback-setup) cover reciprocal peers and a loopback IP test. The phone still needs its private connection to the host.

Select **Encrypt & send**. In **Inbox** inspect the current send, Refresh, Reply or Stop sending. Only a verified peer receipt marks delivery. An unconfirmed letter can already have arrived. Check with the peer before resending. An interrupted process loses the active outbound queue. Keep clocks aligned. Open **Station log** to filter received entries by type, inspect link counts and see the most recent shared position by contact.

| Format | What to do | Useful result |
| --- | --- | --- |
| Message | Type a short invitation. | One-to-one conversation and reply. |
| Packet mail | Write a longer note. Use an exported letter if disconnected. | Pass a private note across a gap in connectivity. |
| Bulletin | Enter a common update for the selected contact. | Keep announcements distinct in the log. No public broadcast. |
| Picture | Select an image and inspect the 160 × 120 preview. | Share a compact color still the peer can save. |
| Video clip | Permit capture and record four seconds. Play the delivered clip. | Sixteen silent 64 × 48 frames packed by WebAssembly. No continuous call. |
| Voice note | Record five seconds with permission. Play back after receipt. | A brief 8 kHz mono spoken update. |
| Slow-scan TV | Load an image and inspect the 320 × 256 preview. On receipt save the picture or **Save Martin M1 audio**. | A local WAV for review, about 115 seconds. The radio carries digital image data. No analog transmitter is keyed. |
| File | Select an expected attachment up to 128 KiB. Save on receipt and review before opening. | Move small documents without an external file server. |
| Position | Enter sample coordinates or explicitly use the current position. Review the recipient before sharing. | Plot the latest shared point and six-character locator on an offline grid. |
| Field form | Fill a structured note with event, need and time. | Keep field reports consistent across shifts. |
| Signal report | Record intelligibility or link observations. | Compare conditions by time and route. |
| Contact confirmation | Reply with the contact time and method. | Add a human confirmation alongside the automated receipt. |
| Log entry | Summarize a completed check. | Keep a searchable-by-type handover trail. |
| Telemetry | Paste a short measurement with unit and timestamp. | Relay observations without giving a message control authority. |
| Weather | Enter a local observation, place and time. | Exchange field conditions without a live feed. |

Text is limited to 4,096 UTF-8 bytes. Use short text for slow links. Pictures and clips can take minutes. Protect location, microphone and camera permissions. The paired robot sees message contents. Metadata such as timing, fingerprints and packet length remains observable. Use the [coverage table](../../singularity/COVERAGE.md) when planning connectivity.

**Assisted drafts.** In Radio, type a short 64-character ASCII prompt or message, choose **AI draft** and inspect its source. If local text inference is unavailable the host can offer a labeled status template. **Refresh draft** retrieves a proposal, including one from an MCP client. Choose **Use draft**, edit, acknowledge review and select **Review in The Singularity**. Choose the destination and approve there. Offline **Test local message** stays local.

## BotCoin rehearsal

This separate permissioned BotChain uses test units with no monetary value. It has no independent certification. Message keys and wallet keys serve different jobs.

1. Close a conflicting instance. From the repository root run `BC_INSTANCE=solo sh botchain/run.sh Derby`. Open the private link and **Tools → BotCoin wallet**. Enter the local 32-character owner code, use a new passphrase and protect the local state. A new pairing displaces the last. **Lock wallet** after use.
2. For a fleet use the [enrollment walkthrough](../../botchain/README.md#enroll-robots). Create separate identities, exchange public robot cards, verify a common genesis and check matching chain IDs. Use separate private directories. A solo instance does not automatically join a fleet.
3. With the documented three-node test roster, open FoxyBot's **Receive → Reserve**, copy the address and choose Derby's **Send** with the primary policy. Enter 2 test units and review the recipient, amount, fee and policy. Check confirmation on both. Send 1.25 from FoxyBot's reserve to Riff-Deck's primary address. Pending outputs cannot be spent twice.
4. Review confirmed balances, network health and height. Use the [offline verifier and balances](../../botchain/README.md#verify-a-chain-offline) on a consistent copy of public blocks. Stop at a mismatch. Test radio, KISS and IP validator links separately. When sharing the same host with chat, use distinct KISS TCP ports. Station fallback permissions are separate from validator configuration.
