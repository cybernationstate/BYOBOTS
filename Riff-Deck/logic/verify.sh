#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p out
V=${VERILATOR:-verilator}
Y=${YOSYS:-yosys}
N=${NEXTPNR:-nextpnr-ice40}
"$V" --cc --exe --build -j 3 --top-module guard guard.sv testbench.cpp --Mdir obj_dir
./obj_dir/Vguard >out/simulation.txt
cat out/simulation.txt
"$Y" -p 'read_verilog -formal -sv guard.sv; prep -top guard; async2sync; chformal -lower; opt_clean; sat -verify -prove-asserts -seq 3 -tempinduct -maxsteps 12' >out/proof.log
grep 'SUCCESS' out/proof.log
"$Y" -p 'read_verilog -sv guard.sv; synth_ice40 -top guard -json out/guard.json; write_verilog -noattr out/guard_gates.v; stat' >out/synthesis.log
"$N" --up5k --package sg48 --pcf guard.pcf --json out/guard.json --asc out/guard.asc --freq 12 --seed 7 --report out/timing.json >out/layout.log 2>&1
grep 'Max frequency' out/layout.log
