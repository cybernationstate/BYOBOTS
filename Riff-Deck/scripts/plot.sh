#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 scripts/radio_board.py
cd hardware/Radio
mkdir -p fab
kicad-cli sch erc --exit-code-violations -o erc.txt Radio.kicad_sch
kicad-cli pcb drc --exit-code-violations --schematic-parity --refill-zones --save-board -o drc.txt Radio.kicad_pcb
kicad-cli sch export pdf -o Radio.pdf Radio.kicad_sch
kicad-cli sch export netlist --format kicadxml -o Radio.xml Radio.kicad_sch
# Publish a portable source reference without embedding the build directory.
python3 -c 'from pathlib import Path; import re; p=Path("Radio.xml"); p.write_text(re.sub(r"<source>[^<]*</source>", "<source>Radio.kicad_sch</source>", p.read_text()))'
kicad-cli pcb export gerbers -o fab/ -l F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts Radio.kicad_pcb
kicad-cli pcb export drill -o fab/ --format excellon --excellon-separate-th --generate-report --report-path drill.txt Radio.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --smd-only -o positions.csv Radio.kicad_pcb
kicad-cli pcb render -o Radio.png --width 1240 --height 880 --zoom 1.16 Radio.kicad_pcb
