# Review sheet  /  The Invitation

[Launch library](README.md) · [Inspection CSV](data/inspection.csv) · [Shot list](data/shots.csv)

![Four separate inspection scenes for the two ground robots, the speaker enclosure and the radio carrier](art/07-workshop.jpg)

## What this edition checked

The product baseline is [e6310ff](https://github.com/cybernationstate/BYOBOTS/commit/e6310ff21a99a14d5942bc06c07c185e2999f14b). The launch edition adds guides and media. It leaves the controller, design files, weights, restored executables and firmware unchanged.

| Check | Result on the baseline with this documentation | Boundary |
| --- | --- | --- |
| Release and visual identity | The three restored manifests matched 2,927, 3,013 and 3,104 files. Branding, model checks and packaged Linux self-tests passed. | No platform or safety certification. |
| Motion and examples | The three profiles expose 28, 65 and 13 menu entries. The monitor lists 28, 32 and 16 axes. Each host replayed 34 flight and 16 leg examples successfully. Two pairs of FoxyBot entries share trajectories. | Recorded inputs cover the listed cases only. |
| Browser walk-through | A phone-size Chromium viewport displayed all three menus. Rink two-step, Bamboo wave and takeoff ran. The issued ticket, image scan, simulated hover, empty-mat check and one-shot hatch exercise succeeded. | Emulated touchscreen. No live aircraft or physical release. |
| Station | Browser checks exercised three key creations, peer trust, signed mail, scan image and audio export, captured test media, encrypted transfer, inbox, position and filters. Each product's radio bank check counted 24,693 entries. | Test data on a local host. No private addresses are distributed. No over-the-air test or repeater availability claim. |
| Artwork | The project check compares the current image set with the four ZIPs, byte for byte. Chromium decoded the 83 current and historical image files in this checkout. | Inspect the final film separately. |
| Editorial | The [edit list](data/shots.csv) spans 24 consecutive four-second shots at 60 fps. Its last boundary is frame 5,760 and stereo sample index 9,216,000 per channel, both exclusive. The three books contain 15, 30 and 22 pages. | Page and timing checks. The final audiovisual assets have yet to be made. |

For repeat tests use [Engineering](Engineering.md#build-and-prove-one-revision), [the fixture selector](Checks.md), [the station test](../../singularity/tests/mobile.py) and [the repository image check](../../.github/scripts/check_images.py). Run inside an isolated checkout with dummy data. The measurements above should change if release contents change.

## Keep a private review copy

For each review note the revision, shot or part number, tool and version, device, date, expected value, observed value, evidence location, role and decision. Use **pending**, **revise** or **accepted**. Keep the private register separate from exported examples. Record each failed take before replacing it.

| Owner | Evidence requested in the next session | State |
| --- | --- | --- |
| Art and continuity | Resolve guest rights and source terms. Approve the actual crest variants and color reference. Verify the four legs and nine roots in FoxyBot's turntable, eight wheels on Derby and eight rotor stations on Riff-Deck. | Pending |
| Layout | Check seats, eye lines, transport routes, receiver responses and a recognizable guest payoff at the rail. Compare against the [cast map](Cast.md). | Pending |
| Character and effects | Provide clean lens and side-view playblasts of the shutter, fictional portal, controlled descent, contact, compression, roll, fan and paper. Check the crowd stays outside the empty stage. | Pending |
| Lighting and crowd | Inspect silhouettes, reflections, hair, aliasing, duplicate faces and nearby hand contact. Retain a lower-cost crowd fallback and a signed-off reference frame. | Pending |
| Voice and music | Record model source, rights and approval per stem. Review line clarity over the growing bass, the quiet half-beat, local and distant crowd responses and the answering taps. Measure decoded loudness and peaks. | Pending |
| Edit and access | Check the 5,760-frame master, all cue positions, transcript, captions, motion-free version, flash review and translated safe areas. | Pending |
| Web | Compare final frame and first live frame, measure load and input, test all three trials, keyboard and touch, skip, replay, denial, failure and offline paths. Attach the [demo test matrix](Demo.md#performance-and-failover-contract). | Pending |
| Production lead | Review permissions for guest marks, art, models, voices, likenesses and distribution. Confirm no private metadata or material from the rehearsal remains. | Pending |

## Hardware is reviewed separately

Copy [inspection.csv](data/inspection.csv) for each mock-up. Its rows are starter characteristics only. Add the drawing revision, calibration status, inspection date, method, approved tolerance source, evidence and any rework decision. Never populate a measured value with a design nominal. Leave each missing tolerance, unsupported component or unresolved conflict on **HOLD**. Use the [factory procedure](Manufacturing.md) for release authority. Film approval cannot release a hardware revision.

Review exports for GPS, contact details, real tickets, callsigns, private screens, faces without permission, passphrases, private keys, recovery files, pairing addresses and wallet state. Use fictional contact names and an inert, non-redeemable image for close-ups. Keep identifying approvals in the private production record.
