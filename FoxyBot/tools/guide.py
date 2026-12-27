"""Build the field guide using the product's design sheets and console captures."""

from pathlib import Path
import json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

r = Path(__file__).resolve().parents[1]
product = json.loads((r / "product.json").read_text())
name = product["name"]
fox = name == "FoxyBot"
assert fox or name == "Derby"
ink = "#142535"
dark = "#0A1925"
gray = "#415768"
accent = "#A23F21" if fox else "#006775"
light = "#FFC791" if fox else "#46E6EF"
base = "https://github.com/cybernationstate/BYOBOTS/blob/main/" + name + "/"
c = Canvas(str(r / "Guide.pdf"), pagesize=(900, 660), invariant=1, pageCompression=1)
c.setTitle("BYOBOTS | " + name + " | Model and controls")
c.setAuthor("Cyber Nation State, Incorporated")


def text(x, y, t, size=12, color=ink, font="Helvetica"):
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    c.drawString(x, y, t)


def block(x, y, t, w=365, size=13):
    for line in simpleSplit(t, "Helvetica", size, w):
        text(x, y, line, size, gray)
        y -= size * 1.38
    return y


def box(x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, y, w, h, stroke=0, fill=1)


def pic(t, x, y, w, h):
    c.drawImage(
        str(r / "design" / (t + ".jpg")),
        x,
        y,
        w,
        h,
        preserveAspectRatio=True,
        anchor="c",
    )


def title(i, k, h):
    text(
        38,
        622,
        "BYOBOTS     /     " + name.upper() + "     /     " + k,
        11,
        accent,
        "Helvetica-Bold",
    )
    text(790, 622, "R4     /     0" + str(i), 11, accent, "Helvetica-Bold")
    text(36, 565, h, 36, ink, "Helvetica-Bold")
    box(38, 42, 824, 1, "#B8C7CC")
    text(38, 21, "CYBER NATION STATE, INCORPORATED", 9, gray, "Helvetica-Bold")
    text(636, 21, "SIMULATION    /    CONCEPT GEOMETRY", 10, accent, "Helvetica-Bold")


def head(x, y, s):
    text(x, y, s, 16, accent, "Helvetica-Bold")


def link(x, y, label, file):
    text(x, y, label, 13, accent, "Helvetica-Bold")
    c.linkURL(base + file, (x, y - 4, x + 185, y + 16), relative=0, thickness=0)


pic("Character", 0, 60, 900, 600)
box(0, 0, 900, 60, dark)
text(29, 25, "BYOBOTS  ™   /   R4", 13, light, "Helvetica-Bold")
text(230, 25, "Build Your Own Bots", 15, "#FFFFFF", "Helvetica-Bold")
text(
    581,
    25,
    "Four paws    /    Nine tails    /    32 axes"
    if fox
    else "1,000 mm    /    Eight wheels    /    28 axes",
    13,
    light,
)
c.showPage()
title(2, "DESIGN", "The nine-tail fan" if fox else "One metre on eight wheels")
pic("Model", 38, 205, 293, 326)
pic("Rear", 343, 205, 293, 326)
pic("CyberNation", 668, 365, 169, 162)
head(659, 338, "Cyber Nation")
block(
    659,
    315,
    (
        "Rust, cream and amber carry the red panda palette into the robot and flags on the chest."
        if fox
        else "The two aerials, cyan eyes and orange crown stripe echo the robot on the original racing emblem."
    ),
    202,
    12,
)
head(38, 176, "Form and setting")
block(
    38,
    150,
    (
        "The round ears, pale cheeks and dark limbs follow Ailurus fulgens. Bamboo, rhododendrons and mountain mist place FoxyBot in the eastern Himalayas and southwestern China. The nine ringed tails are a fictional addition."
        if fox
        else "The 1,000 mm standing height includes the integral skates. Each boot has a front and rear truck, two 68 mm wheels per axle and an orange toe stop. The cyan wheel hubs and helmet lights repeat the rink colors."
    ),
    379,
    12,
)
head(456, 176, "Inspect the assembly")
block(
    456,
    150,
    (
        "The neutral assembly spans 1,146.5 × 1,105.1 × 1,020.8 mm. In Rear, trace four tails on each side of the central tail."
        if fox
        else "The neutral assembly spans 490 × 353 × 1,000 mm. The wheel contact plane is zero. Both the crown stripe and aerials reach 39.37 inches."
    )
    + " GPU bay reveals the 323 × 140 × 56 mm graphics card envelope. The STEP geometry is a design study with overlapping shells.",
    396,
    12,
)
c.showPage()
title(
    3,
    "MOBILE CONTROLS",
    "Try a ripple across the fan" if fox else "Start with the two-step",
)
pic("Mobile", 38, 65, 225, 478)
x = 297
for y, a, b in [
    (
        513,
        "01    Open the console",
        "Save Console.html locally and open it in a WebGL 2 browser. The offline simulator starts in Manual. Drag the model to orbit, use Recenter for the original camera and select Sheet to save the turnaround.",
    ),
    (
        399,
        "02    Run a routine",
        (
            "Tap Fan wave, then choose Rear to see the wave cross all nine tails. In Maneuvers, try Nine-tail bloom, Trot or Paw. The catalog includes 65 entries."
            if fox
            else "Tap Two-step for an eight-second routine. Watch the alternating knees, ankle angle and arm swing. Try Slalom next, then choose Maneuvers and search for Toe jam. The catalog includes 28 entries."
        ),
    ),
    (
        290,
        "03    Take control",
        (
            "The left stick controls travel and turning. Use the right stick to side-step or change height. Axes exposes a common sweep and lift plus one trim per tail. Tail 1 is on the left in Rear. Pose lock suppresses travel."
            if fox
            else "Use the left stick for speed and turning. Lean or pitch with the right. Under Axes, adjust stride, knee lift and skate yaw for each foot. Axle override enables the four truck sliders. Recenter changes only the camera."
        ),
    ),
    (
        176,
        "04    Return to neutral",
        "Moving a stick or axis interrupts a routine. Tap Neutral to clear inputs. Autopilot follows simulated waypoints and locks the manual controls. Stop ends motion. Select Manual again to resume.",
    ),
]:
    head(x, y, a)
    assert block(x, y - 25, b, 537, 12.5) > y - 111
c.showPage()
title(4, "INSTALLATION", "Run the local host")
head(38, 513, "01    Restore the checkout")
block(
    38,
    488,
    "In the BYOBOTS root, use Python 3.9 or later to unpack the local dependencies and verify the release. Keep the package files together. On Windows, use py -3 in place of python3.",
    383,
)
box(38, 370, 390, 41, dark)
text(50, 385, "python3 restore.py " + name, 13, light, "Courier-Bold")
head(38, 330, "02    Launch or install")
block(
    38,
    305,
    "On Linux x86-64, run sh "
    + name
    + "/run.sh. For a per-user installation use sh "
    + name
    + "/install.sh. The Linux host requires OpenSSL 3.5. On Windows x64, open Start.cmd or Install.cmd in the product folder. Windows and macOS operation remain untested.",
    380,
)
head(38, 163, "03    Pair a browser")
block(
    38,
    138,
    "Open the complete private URL printed by the host. For a phone, configure TLS on a trusted network as described in the build guide. Keep the URL private. End the session with Stop and close the host with Ctrl+C.",
    382,
    12,
)
pic("Compute", 497, 301, 302, 241)
head(462, 261, "Development limits")
block(
    462,
    235,
    "This simulator sends no motor commands. The appearance model has no verified mass, balance, cooling, wiring or dynamic clearance results. Use the radio loopback for bench work. The optional BotChain wallet runs on a test network.",
    393,
    12.5,
)
head(462, 128, "Repository links")
link(462, 96, "Build and ROS 2 guide", "docs/Build.md")
link(662, 96, "Motion catalog", "docs/Maneuvers.csv")
link(462, 69, "Radio setup", "docs/Radio.md")
link(662, 69, "STEP assembly", "mechanical/" + name + ".step")
c.showPage()
c.save()
