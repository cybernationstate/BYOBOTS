# Take the controls

[Launch library](README.md) / [Install](Installation.md) / [Printable fieldbook](print/Fieldbook.pdf)

![A phone operator moves Derby, checks a peer and finds Stop](art/08-controls.jpg)

The comic teaches the gesture. Read the **bold labels** on the actual console. Start at [Derby](Derby.md), [FoxyBot](FoxyBot.md) or [Riff-Deck](Riff-Deck.md) for a complete first exercise.

## Drive and direct

| Control | Use it | What you gain |
| --- | --- | --- |
| Manual and pilot | Connect with the private address or open the offline file. Choose Manual first. A served session accepts one active pilot. | A clear handover between a person, routine and automation. |
| Sticks and gain | Hold either pad. Release to recenter that pad. Reduce Stick gain for small corrections. Tap the gain value to restore 65%. | Momentary control without editing 28 or 32 channels. |
| Keyboard | Ground W/S controls travel, A/D turns. Left/right arrows lean or sidestep. Up/down changes torso pitch or body height. On Riff-Deck use W/S for pitch, A/D for roll, arrows for yaw and climb. | Desktop rehearsal without touch input. |
| Sticks shortcuts | Derby has Two-step and Slalom. FoxyBot offers Fan wave and Trot. Riff-Deck has Take off and Land. | Immediate product-specific demonstrations. |
| [Maneuvers](Motions.md) | Search by caption, source or ID. Tap a row once. The action strip shows progress. A stick or axis supersedes the routine. Use End pattern to cancel it. | Replay 106 named choices with consistent timing. |
| [Axes](Axes.md) | In Manual move an individual slider. Tap its value to zero it. Values hold, unlike sticks. Center all axes before changing tasks. | Isolate a truck, joint, tail or camera command. |
| Autopilot | Enter Manual, then select Autopilot. Watch the waypoint label and observe manual controls dim. Return to Manual to intervene or Stop to end. | Compare a built-in patrol with your own route. A host client can supply a bounded path. |
| Neutral / Stop | Neutral cancels an active manual command. Use Stop or Space outside input fields to stop control. Tab hiding and loss of focus also request Stop. | Clear stale input. The watchdog expires after 400 ms without a valid refresh. This is a software control. |
| Motion monitor | Choose Tools → Motion monitor and inspect the live channel values. Compare left to right before attempting an imported clip. | Separates the command from the visual pose. |
| Reset position | In offline Tools choose Reset position. Hosted consoles refuse this operation. | Start again without stale pose or trial state. |

## Look inside

| View | Try this | Use |
| --- | --- | --- |
| Body / Array | Drag to orbit and inspect each side. Recenter restores the default camera. | Observe heading, position and the whole assembly together. |
| Rear / Sheet | On the two ground models choose Rear, then Sheet. | Compare the CAD-derived view to the illustrated design. |
| Deck / Hatch | On Riff-Deck, look at the amp enclosure and then underneath it. | See whether the projected packet clears the rails. |
| GPU bay | Select GPU bay and rotate. Return to Body or Array. | See the orientation of the compute reservation without removing a panel. |
| FPV | Enter the first-person preview while stationary, then try one slow yaw. | Practice framing from the model's viewpoint. |
| Camera | On the paired host provide `--camera /absolute/path/latest.jpg` from a trusted local encoder. Select Camera. Stale or unavailable frames return to the model view. | Compare a recent onboard still with the simulated camera. This is polling, with no live piloting guarantee. |
| Status strip and compass | Compare the current action, heading, position and height or pose before and after a change. | Diagnose the wrong axis, mode or point of view. |

## Read, play and learn

| Tools tile | Action | Benefit and limit |
| --- | --- | --- |
| Story shelf | Open a title and read the short sections. Stop for a prediction before the last section. | Six built-in fables support discussion without a service. |
| Math practice | Choose the correct product. Errors invite another try. Correct answers advance the counter. | A 121-question cycle covers ordered pairs from 2 through 12. |
| Import game | Choose a trusted local .wasm smaller than 262,144 bytes. Open the built-in [example](../../Derby/assets/math.wasm) for a file-based trial. | A worker checks a multiplication exercise interface. This is a specific quiz format. |
| Local inference | On the served app run the four-channel synthetic fixture. Read the classification or rejection. | Compares local processing without collecting human data. [Research limits](Lab.md). |
| Radio | While stopped browse the channel bank, store a virtual VFO, run the receiver example or review a draft. | Practice frequency selection separately from message transport. |
| The Singularity | Pair with the Linux host, create keys and verify a peer. | Signed private letters, clips and reports over an authorized route. |
| Prize hatch | Only on Riff-Deck. Issue and verify a fresh claim, then complete the [empty-mat simulation](Riff-Deck.md). | Rehearse verification and the one-use state transition. |
| BotCoin wallet | Launch a separate test instance. Pair with its owner code. | Practice enrolled robot transfers without real funds. |

### Story shelf prompts

- **The Lion and the Mouse** — When did the helper change places with the hero?
- **The Crow and the Pitcher** — Which single action would you repeat?
- **The Hare’s Shortcut** — What would you check before following a shortcut?
- **The Wind and the Sun** — When did trying harder stop helping?
- **The Fisher and the Moon** — What would you observe before choosing?
- **The Seed Keeper** — What can a small choice change over time?

## Continue by role

- [Radio, 15 message formats, files, keys and test wallet](Network.md) covers each connected workflow.
- [Local AI, optional downloads and validation](Lab.md) separates trained inference, data conversion and external requests.
- [Engineering](Engineering.md) covers the host CLI, HTTP, model tools, ROS topics, WebAssembly and profile extensions. [Verification catalog](Checks.md) indexes the 50 recorded conversion and policy examples.
- [Assembly](Assembly.md) and [Manufacturing](Manufacturing.md) cover mechanical fit, computer layout, RF hardware and release evidence.
- The [launch experience](Demo.md) describes a future combined player. The three current Console.html files run independently.
