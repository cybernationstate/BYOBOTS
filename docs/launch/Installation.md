# Install and pair a robot

[Launch library](README.md) / Operator guide / [Feature index](Features.md)

![A visitor checks the twin sticks, the skate preview, contact verification and Stop](art/08-controls.jpg)

Start with a single offline console for motion. Use the full Linux build to add a paired phone, local models, private messaging or a test wallet. No physical robot is needed for an offline trial.

## Choose the right build

| Goal | Prepare | Result |
| --- | --- | --- |
| Offline | One downloaded Console.html and a recent browser with WebAssembly, WebGL 2, gzip DecompressionStream, graphics acceleration and touch or mouse | Motion, cutaways, learning tools, the radio directory and simulated Riff-Deck claims. |
| Native | Full checkout, Git, Python 3.9+ for restoration, Linux x86-64, compatible C++ runtime and OpenSSL 3.5+. Plan several GB for checkout and unpacked hosts. | Loopback operator service, private station and CPU inference. No desktop GPU is needed for the first trial. |
| Mobile | Running Linux host on a trusted LAN, matching TLS certificate and private key for the robot's exact IP, phone browser negotiating TLS 1.3 with X25519MLKEM768. | One pilot controls the hosted simulation. Media capture requires permission. |
| Windows | Windows x64 and Python 3.9+. The cross-built host remains untested. | Local simulation and packaged ONNX path. No Windows station, direct GGUF or physical serial in this release. |
| Optional | [Development tools](Engineering.md), [model inventory](Lab.md) and [radio bench](Assembly.md) | Prepare only what the exercise needs. ARM and macOS host ports are unverified. |

## A • Open a single file

Follow [Derby](../../Derby/Console.html), [FoxyBot](../../FoxyBot/Console.html) or [Riff-Deck](../../Riff-Deck/Console.html). In GitHub use **Download raw file** and keep the .html extension. Open it from disk. A repository preview will only display the source.

1. Wait for the model, status and sticks. Select **Manual** if needed. Drag the scene, then choose **Recenter**.
2. Tap Derby’s **Two-step**, FoxyBot’s **Fan wave** or Riff-Deck’s **Take off**. Try **Neutral**. In the air, choose **Land** before **Stop**. Stop clears the command and is a separate simulation action.
3. Choose **Tools → Reset position** for a fresh offline exercise. The hosted app refuses an offline reset. Continue with [Derby](Derby.md), [FoxyBot](FoxyBot.md) or [Riff-Deck](Riff-Deck.md).

## B • Restore the full checkout

Use a new directory. The restore script reads package pieces from the checkout. Substitute the exact product folder or omit the name to restore all three.

```sh
git clone https://github.com/cybernationstate/BYOBOTS.git
cd BYOBOTS
git rev-parse HEAD
python3 restore.py Derby
sh Derby/run.sh --self-test
sh Derby/run.sh
```

Keep the terminal open. Use the entire printed address including its private fragment. Default ports are Derby 8830, FoxyBot 8831 and Riff-Deck 8832. Add `--port 8850` or another free high port if one is occupied. The default serves this computer only. Stop motion and press Ctrl+C in the terminal to quit.

**Lasting Linux installation.** Close the host and run `sh Derby/install.sh`. It copies runtime files, self-tests and launches. Default folders under `~/.local/opt/byobots/` end in `Derby-4`, `FoxyBot-4` or `Riff-Deck-3`. Launch that folder's run.sh next time. An existing destination stops installation. Supply a new directory as the first argument and `--no-launch` as the second to stage a version. Retain the complete checkout for rebuilding.

**Windows PowerShell.** Run from the checkout root. Change the folder name for another product. Use Install.cmd for a separate installation.

```powershell
py -3 restore.py FoxyBot
.\FoxyBot\Start.cmd
```

## C • Pair a phone

1. Use a private LAN. Set LAN_IP, CERT and KEY to the computer's LAN address and absolute paths to a certificate trusted by the phone and its matching private TLS key. The certificate must cover that IP in its subject alternative names. Keep the TLS key separate from station and payment keys.
2. Run `sh Derby/run.sh --bind "$LAN_IP" --cert "$CERT" --key "$KEY"`. For a second unit of the same product give each a distinct port and absolute `--station-dir` outside the checkout.
3. Open the full HTTPS pairing address on the phone. If asked for a pairing key, use the temporary value from the live terminal. Keep that URL private. Confirm **Paired**, claim Manual and try a short Wave. Test Stop before handing control to another pilot.
4. If the address is disclosed, stop and restart the host to replace the controller secret. Keep the operator console off the public Internet. For radio links follow [The Singularity](Network.md).

## D • Recover a session

| Symptom | Check | Success |
| --- | --- | --- |
| Markup, blank or stuck at loading | Save the raw file again. Enable hardware acceleration and WebGL 2. Open locally. | Model, sticks and status appear. |
| Pilot refused, gray buttons or stopped on tab change | Stop the old pilot. Return from Autopilot to Manual. A missed heartbeat or hidden tab stops control. | One axis changes the monitor and Stop clears it. |
| Missing station or wallet | Use the Linux-served page. Wallet access requires its own launcher and enrollment. | The appropriate tile appears under Tools. |
| Certificate warning | Check time, exact IP, trust chain and hybrid TLS support. Do not bypass a warning. | The correct private origin opens without warnings. |
| Missing runtime or model | Check architecture and free space. Run `python3 restore.py` then `python3 restore.py --check` in a clean complete checkout. | All three manifests match. Inspect local differences before replacing custom work. |
| QR or frame refused | Stop on the ground and issue a fresh claim. Load its original saved image. Check camera permission and freshness. | A single matching image becomes verified. |

## Upgrades and removal

Record the previous revision. Back up private state offline. Follow the [migration guide](../BYOBOTS.md) before upgrading. Resolve ambiguous wallet paths before starting. Self-test a separate copy before switching. To uninstall, stop the service, identify the installed folder and remove only that copy after backup. Preserve the private keys and wallet directories outside the checkout.
