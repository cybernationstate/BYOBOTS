from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from math import sin, cos, pi
from pathlib import Path

P = Path(__file__).resolve().parents[1]
c = Canvas(str(P / "Riff-Templates.pdf"))
c.setTitle("Riff R8 / 1 to 1 baffle checks")
for W in (760, 400):
    c.setPageSize(((W + 60) * mm, 476 * mm))
    c.scale(mm, mm)
    c.translate(30, 52)

    def txt(x, y, msg, s=4, col="#262345", bold=False):
        c.setFillColor(HexColor(col))
        c.setFont("Helvetica-Bold" if bold else "Helvetica", s)
        c.drawString(x, y, msg)

    def stroke(h="#141420", s=0.26):
        c.setStrokeColor(HexColor(h))
        c.setLineWidth(s)

    def cut(x, y, r, ref):
        stroke()
        c.circle(x, y, r)
        stroke("#4B93A9", 0.13)
        c.line(x - 3, y, x + 3, y)
        c.line(x, y - 3, x, y + 3)
        if ref:
            txt(x - r * 0.57, y - 9, ref)

    stroke()
    c.rect(0, 0, W, 376)
    c.setDash(4, 2)
    stroke("#6D9AA7", 0.14)
    c.line(W / 2, 0, W / 2, 376)
    c.line(0, 188 if W == 760 else 202, W, 188 if W == 760 else 202)
    c.setDash()
    txt(
        0,
        405,
        "RIFF  /  R8     +     "
        + ("FRONT  AND  REAR" if W == 760 else "SIDE  PAIR")
        + "     /     FULL SCALE",
        9,
        bold=True,
    )
    txt(
        0,
        392,
        "Panel "
        + str(W)
        + " x 376 x 12 mm     /     Qty 2     /     1:1     /     Print at actual size. Confirm the scale bar in both axes before use.",
        4.8,
    )
    txt(
        0,
        -10,
        "Reference origin at lower left. Black lines show nominal cuts. Blue lines show centers. Gray dashed lines show outer fit.",
        4,
    )
    txt(
        0,
        -20,
        "Check the actual flange, screw pattern, terminal clearance, gasket and fastener retention before machining.",
        4,
    )
    txt(
        0,
        -30,
        "DIMENSIONAL REVIEW   /   NO STRUCTURAL OR FLIGHT RELEASE",
        4,
        "#85194F",
        True,
    )
    if W == 760:
        for x in (119, 641):
            cut(x, 309, 36, "72 mm cutout")
            stroke("#888888", 0.16)
            c.setDash(3, 2)
            c.circle(x, 309, 40)
            c.setDash()
            txt(x - 39, 253, "Center  (" + str(x) + ", 309)    /    depth 42")
            txt(x - 39, 246, "DS18 PRO-TW120B    /    flange 80")
        cut(380, 188, 142.5, "R2SD4-12     /     285 mm cutout    /    depth 92")
        txt(299, 169, "Center  (380, 188)    /    flange OD 329    /    PCD 312")
        txt(
            299, 159, "Eight proposed 5.4 mm holes at 45 degree steps from 22.5 degrees"
        )
        for j in range(8):
            cut(
                380 + 156 * cos(pi * (j + 0.5) / 4),
                188 + 156 * sin(pi * (j + 0.5) / 4),
                2.7,
                "",
            )
        stroke("#888888", 0.16)
        c.setDash(3, 2)
        c.circle(380, 188, 164.5)
        c.setDash()
    else:
        stroke()
        c.ellipse(90.9, 126.75, 309.1, 277.25)
        stroke("#888888", 0.16)
        c.setDash(3, 2)
        c.ellipse(70.5, 106, 329.5, 298)
        c.setDash()
        for i in [-1, 1]:
            for j in [-1, 1]:
                cut(200 + i * 82.4, 202 + j * 60.65, 2.5, "")
        txt(
            130,
            216,
            "R169X3     /     218.2 x 150.5 mm elliptical cutout",
            5,
            bold=True,
        )
        txt(130, 186, "Center  (200, 202)     /     82 mm basket reserve")
        txt(130, 176, "Four proposed 5 mm holes on a 164.8 x 121.3 mm rectangle")
    stroke("#1B2545", 0.4)
    x = W - 90
    y = -40
    c.line(x, y, x + 100, y)
    c.line(x + 100, y, x + 100, y + 100)
    for j in range(11):
        c.line(x + j * 10, y - 2, x + j * 10, y + 2)
        c.line(x + 98, y + j * 10, x + 102, y + j * 10)
    txt(x + 26, y + 5, "100 mm   /   X + Y", 4.6, bold=True)
    c.showPage()
c.save()
