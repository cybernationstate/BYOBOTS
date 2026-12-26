"""Dry-run XY outline for a 104 x 88 mm non-flight paper size reference."""
from pathlib import Path
f=Path(__file__).resolve().parents[1]/'mechanical/packet_outline.gcode'
f.write_text('(R3 packet bounding outline. Review in viewer only.)\n(NO Z MOTION, NO TOOL ENABLE. XY mm. Corners are bounding box.)\nG21 G90 G17 G94\nG0 X10 Y10\nG1 X114 Y10 F300\nG1 X114 Y98\nG1 X10 Y98\nG1 X10 Y10\nM30\n')
