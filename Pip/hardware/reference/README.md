# Electronics / board and harness handoff

Open Pip.kicad_pro and Harness.kicad_pro independently in KiCad 10.0.8. Project-local symbol and footprint tables are included. The former is the fabricated-board candidate. The latter is a module interconnection drawing. USB, camera and display buses represent full cables including returns. Wiring.csv resolves logical ports. Module symbol numbers are drawing indices. Use terminal names and vendor cable pinouts to make a harness. Do not substitute those indices for physical pin numbers. The homegrown module symbols have passive pins, so ERC checks continuity conventions but cannot establish direction, voltage compatibility, ampacity or safe operation. The power blocks describe required functions, not released cell, charger or inverter schematics.

## Interposer P1

Two layers, 1.6 mm FR-4, 35 µm copper target, 60 × 40 mm. Four 3.4 mm NPTH holes at 4 mm offsets. No power rail. Six asynchronous inputs and two readbacks with 330 Ω series and 10 kΩ FPGA-side pull-downs. Logic only, short wires. A 3.3 V steady high from a 0 Ω source is approximately 3.195 V at a biased input. Validate actual drive levels and power-off injection. Do not hot plug. No isolation, flyback, ESD or overvoltage protection is provided on P1.

| P1 pin | Name | J1 field connection | J2 iCEBreaker PMOD 1A | FPGA package |
|---|---|---|---|---|
| 1 | RESET_OK | S2 NC and Nano D8 | 1 | 4 |
| 2 | LOOP_OK | S1 auxiliary NC and D6 | 2 | 2 |
| 3 | UNDOCKED | U1 auxiliary NC and D7 | 3 | 47 |
| 4 | HEART | Nano D2 | 4 | 45 |
| 5 | REQUEST | Nano D3 | 7 | 3 |
| 6 | CLEAR | S2 local NO pushbutton | 8 | 48 |
| 7 | PERMIT | Nano D4 input only | 9 | 46 |
| 8 | FAULT | Nano D5 input only | 10 | 44 |
| 9 | GND | Nano GND | 5 and 11 | GND |

Drive dry-contact sense loops from Nano 3V3 only. PMOD 6 and 12 remain unconnected. Do not mate J2 directly to a 2×6 PMOD. It needs a mapped loom. Square pad is pin 1. A lost ground can invalidate all levels. The sketch and FPGA can veto only a logic indication. Use no power interface in an A0 trial.

Pip_fab_X2.zip includes the X2 gerbers, separate plated and unplated Excellon files and job metadata. The other copy is in fab/. Pip_positions.csv is KiCad output. Pip_CPL.csv and Pip_BOM.csv cover the 16 top SMT placements. Absolute plot origin matches Gerber and drill data, with negative Y in the placement files. Require fab preview registration against the outline before ordering. Hand-install J1 and J2 after verifying header orientation. H1–H4 are holes only. Pip_all_parts.csv covers both assembly stages. Confirm resistor catalog IDs and actual availability at release. No purchase was placed.

System_BOM planning fields are engineering allowances in USD, not supplier quotes. The standalone bench supplies replace the proposed mobile power chain during evaluation. Rows marked Hold require engineering before selection. Pin-level circuit designs inside commercially supplied modules are outside this board release. The harness combines intended mobile functions. In A0 leave the mobile pack, interlock power circuit, K1, U11-U13 and M1-M7 disconnected. Dedicated low-voltage mock contacts may emulate healthy inputs on a supervised, isolated logic bench.

## Verification gates

1. Independently inspect Gerber polarity and scaling, drill registration, plating and footprint land patterns. Confirm board revision and electrical limits of the two modules.
2. On an unpowered sample measure each channel and its return. Inspect solder bridges. Check each resistor and the absence of unintended cross-connections.
3. With isolated 3.3 V test sources, verify each single-wire disconnect, brownout, held-high and held-low heartbeat, guard break, manual reset, stale request and dock transition on a logic analyzer. Confirm no pulse during configuration. Test the independent power disconnect separately under qualified supervision.
4. Before any drive integration, select cable gauge, contactor, BMS, charger, guard, fuses, driver limits and braking or dump path using measured worst-case stall, inrush, regeneration, temperature and fault clearing data. CAN needs two terminations on the final trunk. No torque, current limit or reaction latency in this package is a child-safety rating.
