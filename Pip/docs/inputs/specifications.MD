Below is the provided text structured and formatted as a formal Engineering & System Architecture Specification Sheet optimized for development with GPT-Astra.

SYSTEM ARCHITECTURE & ENGINEERING SPECIFICATION SHEET

Project Title: Next-Generation Child-Friendly Educational & Entertainment Companion Robot
Target Development Environment: GPT-Astra
Reference Baseline: Attached FCC Field Test Reports (Reverse-Engineered Baseline)

1. PROJECT OVERVIEW & OBJECTIVES

The objective is to reverse-engineer, upgrade, and redevelop the baseline robotic platform documented in the attached FCC Field Test Reports. The upgraded system must be a cost-effective, child-friendly educational and entertainment companion featuring upgraded electromechanical actuation, onboard multimedia hardware, custom silicon/logic design, an embedded AI software stack, and manufacturable mechanical enclosures.

2. HARDWARE & ELECTROMECHANICAL SPECIFICATIONS


2.1 Compute & Control Architecture

• Primary High-Level Compute: Raspberry Pi 5
• Low-Level Real-Time Microcontroller: Arduino (integrated for deterministic hardware interfacing)
• Custom Logic Target: Hybrid or standalone FPGA and/or ASIC implementation

2.2 Actuation & Drivetrain Subsystems

• Dynamic Limbs (Legs & Arms): Brushless DC (BLDC) / Quasi-Direct-Drive (QDD) actuators (e.g., CubeMars, Unitree joint motors)
• Precision Axes: Stepper motors (NEMA 17 / NEMA 23) paired with appropriate gearing
• Base / Cost-Effective Drivetrain: Brushed DC gearmotors (775-class motors)
• End Effectors: Simple mechanical grippers for hands

2.3 Multimedia & Human-Machine Interface (HMI)

• Visual Input: Integrated camera module
• Audio Input: Integrated microphone array/module
• Visual Output: Small chest-mounted LCD display (capable of rendering interactive games and media)
• Audio Output: Integrated speaker system

2.4 Power & Connectivity

• Power Supply: Onboard rechargeable battery storage system supporting charging and untethered mobility
• External I/O: USB input port for local firmware/content updates
• Wireless Telemetry & Control: Wi-Fi (primary) and Bluetooth (optional) for remote control via an iPhone device

3. SILICON, FPGA & PCB DESIGN WORKFLOW


3.1 Pre-RTL Architecture Definition

• Define system clock speeds, power budgets, and data throughput requirements prior to code generation.
• Specify external bus interfaces (e.g., PCIe, USB, DDR).
• Partition the hardware architecture into distinct functional blocks.

3.2 RTL Design & Verification

• Hardware Description Language (HDL): Develop Register Transfer Level (RTL) code in Verilog (or SystemVerilog/VHDL) describing synchronous register transfers and combinational logic per clock cycle.
• Simulation Testbenches: Build verification environments (e.g., SystemVerilog UVM) to validate RTL outputs against a golden reference model.
• Formal Verification: Apply mathematical formal verification tools to prove critical design properties hold true across all states.
• Logic Synthesis: Translate RTL into a gate-level netlist optimized for speed, area, and power targeting the chosen FPGA/ASIC cell library.

3.3 Schematic & PCB Engineering

• Draft complete electrical schematics for every subsystem of the product.
• Generate complete OpenPCB manufacturing packages.

4. SOFTWARE, AI & FIRMWARE ARCHITECTURE


4.1 Core Programming Languages

• All system-level software, drivers, and performance-critical modules must be written and optimized in C++ and Assembly wherever possible.

4.2 Embedded AI & Latent Communication Stack

• User Interaction Model: Quantized, edge-optimized deployment of Qwen2.5-Omni-3B
• Musical Entertainment Model: ACE-Music-V1-Flash-main
• Action & Locomotion Layer: Microduck
• Inter-Model Architecture: Implement Plato’s Key for latent-space communication and actuation routing between models

4.3 Behavioral Policies & Content Library

• Embedded Motion & Dance Policies: Integrate codance, G1 Deploy, g1-moves, and sonic-k1 into the action layer.
• Educational/Entertainment Content: Pre-load an assortment of Children’s Fairytale Fables.
• Extensible Game Engine: Support USB-based ingestion of WASM (WebAssembly) files into an internal directory for execution and display on the chest LCD monitor.
• Remote Companion App Interface: Enable iPhone remote control over Wi-Fi (and optional Bluetooth) to play LCD games and control robot functions.

5. MECHANICAL & INDUSTRIAL DESIGN

• Aesthetics: Child-friendly external shell design.
• Design for Manufacturing (DFM): Simplified geometry engineered for rapid prototyping via 3D printing and CNC machining.

6. REQUIRED DELIVERABLES & FILE FORMATS


Domain	Required Formats & Artifacts
Source Code & RTL
	Complete C++, Assembly, AI integration, and Verilog/HDL source code packaged in .zip format
3D CAD & Manufacturing
	.STEP (3D CAD assemblies/parts), .stl (3D printing), and .gcode (CNC/additive toolpaths)
Schematics & PCB
	Complete circuit schematics, OpenPCB libraries (.kicad_sym, .kicad_mod), Gerber X2 files, and Excellon drill files
Assembly & Sourcing
	Bill of Materials (BOM in KiCad/CSV/JLCPCB-compatible formats) and CPL/Centroid pick-and-place files
