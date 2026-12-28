# Manufacturing • First article review

[Launch library](README.md) / [Bench assembly](Assembly.md) / [Inspection record](Records.md)

![Inspecting the individual modules before assembly](art/07-workshop.jpg)

**Release disposition — engineering evaluation only.** No ground design has a production-ready structural drawing set. The aircraft study does not establish safe flight. Do not order a production run, energize drives or substitute a simulator stop for independent isolation. Use these gates to document what remains unresolved before a release decision.

## Route the work

| Gate and owner | Input and operation | Evidence needed to advance |
| --- | --- | --- |
| G0 • Configuration | Freeze product, revision, Git SHA, STEP, part register, board revision, schematics, firmware, vendor drawings, package checksums and applicable licenses. | Controlled list with drawing units and hashes. Reject mixed revisions or historical toolpaths. |
| G1 • Mechanical | Use CAD sections to find shell overlaps. Assign load paths, materials, finishes, fasteners, tolerance stacks, cable bend radii, access, guards and center-of-mass budgets. | Released dimensioned drawings and engineering review. A tessellated preview cannot define machining allowances. |
| G2 • Supply | Reconcile quantities and variants with each purchased drawing. Separate purchased, fabricated, printed, electrical and tooling items. Mark cosmetic, reference-only and safety-critical status. | Approved substitutions, traceable lot records and incoming acceptance characteristics. |
| G3 • Board | Replot the selected RF board, run ERC and DRC, compare netlist, hole map, keep-outs and manufacturer capabilities. Inspect the exported bundle in a second viewer. | Reviewed fabrication and assembly manifest, orientation diagram, accepted drill and stack-up review, documented dispositions for warnings. |
| G4 • Dry fit | Follow [Assembly](Assembly.md) in a supported fixture. Use inert dummies. Check service removal, strain relief and movement envelope before closing the mock-up. | Signed measurement sheet with actuals, photos, tool calibration IDs and a defect log. Hold until missing tolerances are resolved. |
| G5 • Bench electronics | Plan separate logic-only, radio, thermal, power and failure-containment reviews. Prove independent safety functions, wiring insulation, supply limits and grounding with a qualified test owner. | Approved test limits and procedure, instrument records, failure responses and witnessed results. Supply ratings and trip limits remain to be designed. |
| G6 • Pilot lot | Review first-article deviations, hazard analysis, applicable approvals, packaging, service instructions, spare parts and recovery paths. | Quality release, design approval and regulatory review for the actual unit. Any open safety issue blocks release. |

## Build the traveler

Use one record per assembly and one per PCB lot. Give each row a drawing identifier, revision, unit, nominal, tolerance source, actual, gauge identifier, inspection date, disposition and approval role. Use the [sample rows](data/inspection.csv) as a starting point. Never infer a ± tolerance from decimal precision. Mark an undefined characteristic **HOLD**.

- **Derby** — Inspect simultaneous contact of eight wheels, truck parallelism, toe-stop clearance and chassis alignment. Request joint ratings, tip stability, retention and braking data. Inspect the upright computer's service path.
- **FoxyBot** — Verify four supporting feet and nine separately tagged roots. Sweep each plume gauge through the worst neighboring position. Require pinching, tail inertia and neck clearance reviews.
- **Riff-Deck** — Compare speaker pilots to actual driver templates and rear terminal depth. Check the electronics bridge, 155 mm shutter sweep and visible distinction between closed and open in CAD. The hardware sensors, independent supervisor and drive are still design reserves. Preserve unpowered status.

## Package the RF-03 board

Use the product's own `hardware/Radio/` folder. For traceability, the following links show the Derby example. Switch the product root for a different silkscreen.

1. Open [project](../../Derby/hardware/Radio/Radio.kicad_pro), [schematic](../../Derby/hardware/Radio/Radio.kicad_sch) and [board](../../Derby/hardware/Radio/Radio.kicad_pcb) together. Resolve the local symbol and footprint tables. Confirm product text, module pin one, drill fit and routing clearances.
2. Reconcile [population](../../Derby/hardware/Radio/bom.csv), [pins](../../Derby/hardware/Radio/pins.csv) and [positions](../../Derby/hardware/Radio/positions.csv). Verify origin, rotation, side and units in the assembler's viewer. Mark the JP1 shunt open. Treat socket, module, bypass, IF network and through-hole hand work separately.
3. With the approved KiCad environment, use the [plot script](../../Derby/scripts/plot.sh) only on a disposable checkout after reviewing what it regenerates. Compare [ERC](../../Derby/hardware/Radio/erc.txt), [DRC](../../Derby/hardware/Radio/drc.txt) and [drill report](../../Derby/hardware/Radio/drill.txt) with the generated set.
4. In [fab](../../Derby/hardware/Radio/fab/) inspect front and back copper, mask, silkscreen, top paste, edge cuts, plated and non-plated drills, and the job file. Check the outline against the carrier reserve. Confirm stack, copper finish, impedance needs and assembly process with the supplier. Do not infer missing fabrication specifications.
5. Inspect the first unpowered sample for drill breakout, bridging, dry joints, polarity, underside clearance and pad damage. Log continuity and intended isolation. Segregate failures by serial and lot. Decide rework, scrap or deviation, then repeat the affected checks on a new record.

## Handoff, privacy and service

Ship no sample pairing URLs, personal contacts, payment secrets, station identities, individual radio credentials or pre-enrolled wallets. Supply the public release hash, verified installer, named product guide, operating limits, serial label, approved parts list and change log. Generate unique credentials at commissioning.

Keep approved hazardous-energy controls separate from demonstration logic. Consult [robotics safety guidance](https://www.osha.gov/robotics) and the rules governing the actual equipment and site. The screen release is a visual exercise only. [14 CFR 107.23](https://www.law.cornell.edu/cfr/text/14/107.23) illustrates the hazard concern for a US small-UAS context. The mass study is no evidence of eligibility for that regime. This documentation authorizes no real release.

At service intake isolate energy, retain the unit ID and complaint, quarantine contaminated or damaged units, and back up approved configuration without copying identity material to shared drives. Reinspect the affected drawing characteristics and repeat software checks. Record the post-service disposition and return the record to quality.
