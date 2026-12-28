# Bench book • Hardware and installation

[Launch library](README.md) / [Print the workshop book](print/Workshop.pdf) / [Factory checks](Manufacturing.md)

![Dry fitting a skate, counting the fan roots, checking the unpowered cabinet and inspecting a carrier](art/07-workshop.jpg)

**Build stage — inspection models and unpowered fit studies.** The ground shells overlap. Riff-Deck has no validated flight stack. The host has no enabled motor output or physical prize actuator. The boards illustrate a workshop, while the part registers and schematics establish the dimensions. This procedure makes a reviewable mock-up. Signed structural drawings, load limits, fasteners, cable schedules, protection devices and independent energy isolation remain open design work.

## Prepare the bench

1. Log the source revision, product and unit label. Obtain the correct STEP, parts.csv and verification report from the table below. Use a millimetre CAD viewer. In a new document import at 1:1 and compare the three bounds. Check for missing solids before ordering samples. Do not use archived ground toolpaths.
2. Set out a flat reference plate, square, calipers, depth gauge, feeler gauges, padded blocks, soft clamps, lens, labels, nonconductive cable samples and dummy components. Use a static-controlled electronics mat. Separate cosmetic prints from load parts. Use scale models to review layout before attempting a full-size fixture.
3. Isolate and secure energy sources. Keep packs, drive leads, propellers and live payloads off the rig. Use bench supports to carry the mock-up independently of the robot's joints. Protect pinch zones. Never use an active propeller or gravity release to check a dimension.
4. Mark the floor, center plane, front edge and service direction. Record actual dimensions against nominal values. A nominal size is not a tolerance. Send conflicts to engineering before cutting or tightening anything. Photograph the dry fit from front, side and rear without personal identifiers.

| Profile | Files | Neutral width × depth × height | Import check |
| --- | --- | --- | --- |
| Derby R4 | [STEP](../../Derby/mechanical/Derby.step) · [parts](../../Derby/mechanical/parts.csv) · [report](../../Derby/verification/step.json) | 490 × 353 × 1,000 mm | 136 solids, two legs, four trucks, eight wheels |
| FoxyBot R4 | [STEP](../../FoxyBot/mechanical/FoxyBot.step) · [parts](../../FoxyBot/mechanical/parts.csv) · [report](../../FoxyBot/verification/step.json) | 1,146.50 × 1,105.14 × 1,020.81 mm | 209 solids, four paws and nine tails |
| Riff-Deck R3 | [STEP](../../Riff-Deck/mechanical/Riff-Deck.step) · [parts](../../Riff-Deck/mechanical/parts.csv) · [report](../../Riff-Deck/verification/step.json) | 4,017.35 × 4,017.35 × 1,100.70 mm | 358 parts, 648 solids. The separate swept estimate is larger. |

## Derby

![The CAD-derived boot and truck arrangement](../../Derby/design/Rear.jpg)

1. Locate the center body in a cradle, with the two ankle origins equally spaced about the reference plane. Use the [joint file](../../Derby/mechanical/joints.json) to place the hip, knee and ankle proxies. Compare the two nominal 170 mm link lengths per leg. Check handedness before fitting mirrored covers.
2. Place the two trucks on each boot with their axle centers 34 mm above the floor in the neutral pose. Fit four wheel dummies per boot, then the toe-stop gauge. Check simultaneous contact on a flat plate. With no weight on the model, verify that the wheel envelopes and toe stops clear the shell.
3. Position the upright GPU gauge against its carrier. Trial the controller, radio, shoulder and head volumes. Open and close the simulated service path before placing the decorative surfaces. Note every joint sweep crossing a cable corridor.
4. Apply the [blue maker crest](../../Derby/design/CyberNation.jpg) to the round chest seat on the appearance mock-up. Compare the rear and front views. In the digital console preview opposing strides and ankle leveling. Record interference, wheel contact and every unsupported load assumption.

## FoxyBot

![Four legs and nine roots viewed from the rear](../../FoxyBot/design/Rear.jpg)

1. Support the trunk independently. Mark front left, front right, rear left and rear right in the robot's frame. Lay out the four hip, thigh and knee chains from [joint data](../../FoxyBot/mechanical/joints.json). Place one pad at each end. Check a four-point stance before adding shells.
2. Install the horizontal compute gauge, RF gauge and service lead samples while the rear is open. Place the common fan carrier behind the trunk. Keep the cable path out of the sweep and lift axes.
3. Label the center root 5. In rear view place 4 and 6 at 19° either side, then 3 and 7, 2 and 8, 1 and 9 in 19° increments. Add the plume gauges from center outward. Check each one separately, then digitally exercise the common lift, common sweep and neighboring trims.
4. Verify head articulation with the ears and cheeks present. Attach the [copper crest](../../FoxyBot/design/CyberNation.jpg) and compare the neutral silhouette. Flag any contact between the fan, service cover, feet and ground. No free-standing or powered gait test is implied by a flat neutral pose.

## Riff-Deck

![Riff-Deck cabinet and eight radial stations](../../images/Riff-Deck/mechanical/Flight.jpg)

1. Start in CAD with [panel files](../../Riff-Deck/mechanical/panels/). Identify the 760 × 424 × 12 mm sole and roof, 12 mm bulkheads and septum. Lay out the fore, aft, port and starboard faces on the sole model. Add the partitions, check alignment of both chambers and leave the roof removable during the layout review.
2. Reconcile each driver drawing with the [fit gauges](../../Riff-Deck/verification/gauges.json). Two nominal 12-inch bass positions have 282 mm circular gauges with 92 mm depth. Four super-tweeter gauges are 71.2 mm across and 42 mm deep. The two nominal 6 × 9 positions use 216 × 148 × 82 mm gauge volumes. Compare actual basket, flange, magnet, fixing circle, gasket, terminal bend and cone excursion. These model gauges are insufficient to order a specific driver.
3. Set the ITX and GPU dummy volumes on the electronics bridge. Include the RF carrier, camera sightline, amplifier and service lead reservations. Check separations from the sliding cassette. Review the eight stations and swept volumes from [rotor data](../../Riff-Deck/mechanical/rotors.json) in CAD only. Use a scaled template for the full outline. No rotor or battery installation follows.
4. At the underside identify the 140 × 124 × 82 mm cell, 140 × 118 mm rail throat and 155 mm shutter travel. In CAD translate a 104 × 88 × 36 mm box through the opening at full retraction. Verify the narrower half-gap (118−88)/2 = 15 mm. Review [sweep evidence](../../Riff-Deck/verification/hatch.json) and the [wiring reserve](../../Riff-Deck/hardware/wiring-R3.csv). The illustration's performers cross a fictional external portal. Use the QR exercise for motion.
5. Review [screening estimates](../../Riff-Deck/verification/hover.json) separately. The study models 94.81 kg, a 4,048.61 mm swept diameter and an assumed mass split. No allowable payload, endurance or flight clearance is established. Keep the activity to an unpowered model and simulation.

## Shared compute bay

Use a 323 × 140 × 56 mm nonconductive RTX 3060 envelope. The long face is upright for Derby, flat for FoxyBot. The drone register gives its axes as 323 × 56 × 140 mm. Compare the [Derby](../../Derby/design/Compute.jpg) and [FoxyBot](../../FoxyBot/design/Compute.jpg) inspection views. Check the specific cooler, retention bracket, slot or riser, connector latch, cable bend, mounting heads, intake, exhaust and tool withdrawal. Leave space for board removal without disassembling a limb. Inspect the model's Mini-ITX, DC conversion and radio spaces as a set. Require measured thermal data and a power tree before an energized design. The included host uses CPU inference.

## RF-03 installation review

[Derby schematic](../../Derby/hardware/Radio/Radio.pdf) · [FoxyBot schematic](../../FoxyBot/hardware/Radio/Radio.pdf) · [Riff-Deck schematic](../../Riff-Deck/hardware/Radio/Radio.pdf) · [Board view](../../images/Riff-Deck/hardware/Radio/Radio.jpg)

1. Use the matching product's hardware/Radio folder. Compare the board, symbols, pin file, position file and BOM. Align the nominal 75 × 46 × 1.6 mm carrier on the RF_Carrier gauge. Four 3.4 mm mounting clearances have 67 × 38 mm centers. Confirm retention, underside isolation and stand-off height from a released drawing before fitting.
2. With the board unpowered, inspect U1's 20 positions, 2 mm pitch, row spacing of 22 mm and pin-one marker against the exact module drawing. Check C1 100 nF, C2 1 µF and socket clearance. Keep JP1 open during inspection. Use a current vendor-approved module and antenna plan. Route the external lead away from metal pinch points and high-current harnesses.
3. Verify J1 with a continuity meter and the corresponding [Derby](../../Derby/hardware/wiring.csv), [FoxyBot](../../FoxyBot/hardware/wiring.csv) or [Riff-Deck](../../Riff-Deck/hardware/wiring-R3.csv) record. No 5 V logic or RS-232 levels. Verify the disconnected host adapter pinout at both ends.

| J1 | Net and direction | Check before any powered review |
| --- | --- | --- |
| 1 | Regulated 3.3 V to the carrier | Supply isolation, transient rating and absence of unintended shorts |
| 2 | U1 DOUT to host RX | Continuity to the receiver input |
| 3 | Host TX through JP1 to U1 DIN | Open at the removed link. This link does not inhibit every autonomous radio action. |
| 4 | Common ground | Verify the reference return before signal connections |

4. Keep J2 and J3 separate from the antenna. They form the independent 50 Ω low-level receive IF pad. Inspect the nominal 61.9 Ω, 61.9 Ω and 249 Ω population against the schematic. No transmitter power belongs here.
5. Record the installation photographs, continuity map, component revisions, antenna route and unresolved protection or interference concerns. A qualified reviewer controls any later current-limited electronics-only bring-up. Use an already approved pair for [communications setup](Network.md). No public repeater or transmitter is needed for a software trial.
