"""R4 appearance assemblies. World millimetres, Z up, nose toward -Y.
Run python tools/layout.py from either ground product. This is a concept
assembly: intersecting styling layers, envelope solids and untooled joints.
"""

import csv, json, math, gzip
from pathlib import Path
import cadquery as cq
import numpy as np

root = Path(__file__).resolve().parents[1]
product = json.loads((root / "product.json").read_text())
name = product["name"]
assert name in ("FoxyBot", "Derby")
out = root / "mechanical"
out.mkdir(exist_ok=True)
rig, parts, shapes = {}, [], []
assembly = cq.Assembly(name=name)
ivory, shadow, carbon = "FFF1DE", "231C20", "172332"
white, titanium, steel = "F7F6F0", "465268", "8EADC2"
cyan, orange, sun = "00DCEF", "FF640B", "FFAD04"
copper, red, amber, tea, buff = "BC713B", "B64023", "FFAE29", "4B2924", "FFBF71"


def joint(label, pivot, parent="body"):
    assert parent == "body" or parent in rig
    assert label not in rig
    rig[label] = [pivot, parent]


def part(label, group, color, solid):
    assert group == "body" or group in rig
    rgb = tuple(int(color[i : i + 2], 16) / 255 for i in [0, 2, 4])
    assembly.add(solid, name=label, color=cq.Color(*rgb))
    parts.append([label, color, group])
    shapes.append(solid)


def ell(label, g, c, pos, r, angle=0):
    x, y, z = r
    shape = cq.Solid.makeSphere(1, angleDegrees1=-90).transformGeometry(
        cq.Matrix([[x, 0, 0, 0], [0, y, 0, 0], [0, 0, z, 0]])
    )
    if angle:
        shape = shape.rotate((0, 0, 0), (0, 1, 0), angle)
    part(label, g, c, shape.translate(pos))


def box(label, g, c, pos, size, rad=0):
    s = cq.Workplane().box(*size)
    if rad:
        s = s.edges().fillet(rad)
    part(label, g, c, s.val().translate(pos))


def rod(label, g, c, start, end, r, r2=None):
    axis = cq.Vector(end) - cq.Vector(start)
    if r2 is None or r == r2:
        s = cq.Solid.makeCylinder(r, axis.Length, start, axis)
    else:
        s = cq.Solid.makeCone(r, r2, axis.Length, start, axis)
    part(label, g, c, s)


def disc(label, g, c, pos, r, h, ax=0):
    d = [0] * 3
    d[ax] = h / 2
    rod(
        label, g, c, [v - a for v, a in zip(pos, d)], [v + a for v, a in zip(pos, d)], r
    )


def crest(g, y, z, r, metal):
    # The actual Cyber Nation decal is projected onto this round seat in the viewer.
    disc("Badge_Rim", g, metal, (0, y, z), r + 6, 18, 1)
    disc("Badge_Face", g, "090B0E", (0, y - 10, z), r, 4, 1)


def bay(fox):
    g = "body"
    if fox:
        box("RTX3060", g, titanium, (-63, 0, 427), (140, 323, 56))
        box("Mini_ITX", g, "18645B", (88, 0, 417), (18, 170, 170))
        box("DC_ATX", g, copper, (-64, 0, 353), (114, 136, 54))
        box("RF_Carrier", g, "37946D", (41, 0, 430), (14, 116, 75))
        for i in (-1, 1):
            box("GPU_rail_" + str(i), g, steel, (-63, i * 168, 427), (148, 6, 62))
    else:
        box("RTX3060", g, titanium, (0, 49, 597), (56, 140, 323))
        box("Mini_ITX", g, "18645B", (62, 49, 599), (16, 170, 170))
        box("DC_ATX", g, copper, (-64, 53, 566), (44, 121, 142))
        box("RF_Carrier", g, "37946D", (-63, 48, 690), (12, 116, 75))
        for i in (-1, 1):
            box("GPU_rail_" + str(i), g, steel, (i * 34, 49, 597), (6, 148, 332))
    for i in [-1, 1]:
        if fox:
            disc("Fan_" + str(i), g, carbon, (-63, 74 * i, 463), 56, 10, 2)
            disc("Rotor_" + str(i), g, steel, (-63, 74 * i, 470), 20, 5, 2)
        else:
            disc("Fan_" + str(i), g, carbon, (-32, 49, 597 + i * 78), 57, 6)
            disc("Rotor_" + str(i), g, steel, (-38, 49, 597 + i * 78), 18, 5)


def derby():
    bay(False)
    joint("torso", (0, 0, 505))
    joint("head", (0, 0, 747), "torso")
    box("Service_pack", "body", titanium, (0, 51, 596), (202, 197, 352), 30)
    box("Dorsal_cover", "body", white, (0, 149, 604), (176, 26, 284), 12)
    for k in range(5):
        box("Vent_" + str(k), "body", carbon, (0, 162, 670 - 20 * k), (119, 6, 9), 2)
    ell("Pelvis", "body", white, (0, -13, 478), (146, 107, 76))
    for k in range(3):
        disc(
            "Spine_" + str(k),
            "torso",
            [carbon, titanium, carbon][k],
            (0, -14, 523 + k * 25),
            99,
            24,
            2,
        )
    ell("Chest", "torso", white, (0, -25, 651), (156, 122, 114))
    crest("torso", -143, 654, 57, orange)
    disc("Neck", "head", carbon, (0, -8, 760), 62, 76, 2)
    ell("Helmet", "head", white, (0, -16, 870), (157, 134, 126))
    ell("Racing_stripe", "head", orange, (0, -16, 875), (29, 136, 125))
    ell("Visor_frame", "head", titanium, (0, -104, 861), (146, 71, 92))
    ell("Visor", "head", "081220", (0, -112, 860), (139, 71, 85))
    box("Vocoder", "head", steel, (0, -174, 814), (48, 8, 6), 2)
    for sign, tag in [(-1, "L"), (1, "R")]:
        x = sign * 96

        def e(n, g, c, p, r):
            ell(n + "_" + tag, g, c, p, r)

        def h(n, g, c, p, r, b):
            disc(n + "_" + tag, g, c, p, r, b)

        def bar(n, g, c, p, q, a, b=None):
            rod(n + "_" + tag, g, c, p, q, a, b)

        e("Eye", "head", cyan, (sign * 51, -178, 869), (15, 10, 30))
        h("Headphone", "head", carbon, (sign * 150, -8, 865), 64, 36)
        h("Trim_ear", "head", cyan, (sign * 169, -8, 865), 51, 8)
        h("Ear_cap", "head", titanium, (sign * 175, -8, 865), 41, 7)
        bar("Aerial", "head", titanium, (x, 5, 935), (x * 1.26, 5, 990), 7)
        e("Aerial_tip", "head", steel, (x * 1.26, 5, 990), (10, 10, 10))
        a, b, w, p = ["%s%s" % (k, tag) for k in ("arm", "elbow", "wrist", "grip")]
        u = 183 * sign
        joint(a, (u, 0, 685), "torso")
        joint(b, (u, 0, 562), a)
        joint(w, (u, -15, 446), b)
        joint(p, (u, -15, 427), w)
        bar("Humerus", a, white, (u, 0, 679), (u, 0, 558), 34, 27)
        e("Shoulder", a, sun, (u, 0, 686), (62, 70, 54))
        h("Shoulder_axis", a, titanium, (sign * 239, 0, 686), 22, 12)
        h("Elbow", b, carbon, (u, 0, 562), 35, 68)
        h("Elbow_cap", b, steel, (sign * 217, 0, 562), 20, 6)
        e("Gauntlet", b, white, (u, -10, 496), (44, 47, 63))
        e("Light_arm", b, cyan, (u, -54, 496), (8, 5, 36))
        e("Wrist", w, carbon, (u, -15, 438), (27, 28, 28))
        e("Palm", w, titanium, (u, -16, 407), (34, 30, 37))
        for i in range(4):
            xx = u + (i - 1.5) * 16
            bar(
                "Digit_" + str(i),
                p,
                carbon,
                (xx, -23, 395),
                (xx, -33, 356 + abs(i - 1) * 4),
                7,
            )
        bar("Thumb", p, white, (u - sign * 21, -30, 417), (u - sign * 41, -42, 384), 10)
        thigh, knee, foot = "hip" + tag, "knee" + tag, "boot" + tag
        joint(thigh, (x, 0, 480))
        joint(knee, (x, 0, 310), thigh)
        joint(foot, (x, 0, 140), knee)
        h("Hip", thigh, carbon, (x, 0, 477), 53, 103)
        e("Thigh", thigh, white, (x, 0, 400), (59, 65, 93))
        h("Knee", knee, carbon, (x, 0, 310), 55, 106)
        h("Knee_pin", knee, steel, (x + sign * 55, 0, 310), 26, 8)
        e("Kneecap", knee, orange, (x, -50, 310), (48, 30, 49))
        bar("Shin", knee, white, (x, 0, 286), (x, 0, 142), 44, 58)
        e("Trim_shin", knee, cyan, (x, -51, 207), (9, 8, 43))
        h("Ankle", foot, carbon, (x, 0, 141), 38, 121)
        box("Sole_" + tag, foot, carbon, (x, -13, 85), (135, 242, 25), 11)
        box("Boot_" + tag, foot, white, (x, -13, 120), (138, 237, 73), 34)
        e("Toe", foot, orange, (x, -79, 127), (70, 72, 43))
        e("Cuff", foot, orange, (x, 28, 148), (64, 63, 44))
        bar("Stop", foot, orange, (x, -112, 72), (x, -141, 31), 21, 25)
        for end, y in [("F", -84), ("B", 61)]:
            truck = tag + end
            joint(truck, (x, y, 34), foot)
            box("Truck_" + truck, foot, titanium, (x, y, 57), (65, 43, 45), 6)
            disc("Axle_" + truck, truck, steel, (x, y, 34), 10, 151)
            for k in [-1, 1]:
                v = truck + ("_in" if k == -sign else "_out")
                disc("Wheel_" + v, truck, "00B9D2", (x + k * 56, y, 34), 34, 35)
                disc("Hub_" + v, truck, carbon, (x + k * 74, y, 34), 21, 4)
                disc("Trim_hub_" + v, truck, cyan, (x + k * 77, y, 34), 13, 3)
                disc("Tick_" + v, truck, white, (x + k * 75, y + 24, 34), 4, 3)


def foxy():
    bay(True)
    joint("head", (0, -218, 526))
    joint("tail", (0, 265, 433))
    ell("Frame", "body", tea, (0, 0, 411), (208, 323, 151))
    ell("Saddle", "body", red, (0, 43, 472), (194, 236, 105))
    ell("Breastplate", "body", ivory, (0, -178, 410), (206, 173, 151))
    ell("Haunch", "body", ivory, (0, 169, 408), (195, 152, 133))
    crest("body", -354, 400, 72, copper)
    disc("Neck", "body", shadow, (0, -194, 535), 123, 120, 2)
    disc("Collar", "body", copper, (0, -194, 553), 129, 29, 2)
    ell("Head", "head", red, (0, -257, 689), (234, 178, 177))
    ell("Jaw", "head", ivory, (0, -305, 622), (193, 134, 96))
    for sign, tag in [(-1, "L"), (1, "R")]:

        def e(n, c, x, y, z, a, b, h, angle=0):
            ell(n + tag, "head", c, (sign * x, y, z), (a, b, h), sign * angle)

        e("Ear", ivory, 166, -240, 817, 85, 60, 92, 28)
        e("Ear_inner", tea, 166, -274, 819, 63, 43, 72, 28)
        e("Ear_rim", red, 164, -206, 819, 73, 39, 85, 28)
        e("Cheek", ivory, 146, -364, 658, 81, 47, 54, 29)
        e("Mask", tea, 105, -399, 658, 48, 36, 84, -31)
        e("Brow", ivory, 77, -399, 767, 48, 23, 24, -28)
        e("Socket", shadow, 84, -420, 699, 47, 30, 52, -16)
        e("Iris", "BB570E", 84, -441, 697, 36, 18, 41)
        e("Eye_iris", amber, 84, -449, 696, 29, 13, 34)
        e("Pupil", shadow, 82, -458, 699, 21, 12, 28)
        e("Glint", white, 74, -467, 716, 10, 7, 12)
        e("Muzzle", ivory, 35, -431, 624, 65, 53, 41, 9)
        e("Fang_patch", ivory, 146, -372, 643, 59, 29, 41, 23)
        rod("Smile_" + tag, "head", shadow, (0, -483, 604), (sign * 44, -484, 613), 3)
        disc("Comms_" + tag, "head", copper, (sign * 215, -230, 660), 50, 31)
        disc("Comms_core_" + tag, "head", tea, (sign * 232, -230, 660), 32, 7)
        for end, direction in [("F", -1), ("B", 1)]:
            x, y = sign * 200, direction * 164
            leg = end + tag
            low = leg + "k"
            knee = y + direction * 48
            paw = y + direction * 93.76
            joint(leg, (x, y, 416))
            joint(low, (x, knee, 255), leg)
            disc("Hip_" + leg, leg, shadow, (x, y, 416), 79, 93)
            ell("Pauldron_" + leg, leg, ivory, (x, y, 409), (86, 103, 99))
            rod("Thigh_" + leg, leg, tea, (x, y, 401), (x, knee, 253), 75, 53)
            ell("Shield_" + leg, leg, red, (x + sign * 37, y, 370), (58, 91, 98))
            disc("Hip_pin_" + leg, leg, copper, (x + sign * 95, y, 389), 22, 9)
            disc("Knee_" + leg, low, shadow, (x, knee, 255), 59, 122)
            disc("Ring_" + leg, low, copper, (x + sign * 62, knee, 255), 47, 20)
            disc("Bearing_" + leg, low, tea, (x + sign * 73, knee, 255), 30, 9)
            disc("Trim_pin_" + leg, low, amber, (x + sign * 80, knee, 255), 14, 7)
            rod("Shin_" + leg, low, tea, (x, knee, 246), (x, paw, 48), 49, 58)
            disc("Ankle_" + leg, low, copper, (x, paw, 104), 64, 22, 2)
            disc("Pad_" + leg, low, shadow, (x, paw - 18, 12), 68, 24, 2)
            ell("Paw_" + leg, low, tea, (x, paw - 19, 50), (77, 89, 49))
            for i in range(3):
                ell(
                    "Toe_" + leg + str(i),
                    low,
                    ivory,
                    (x + 45 * (i - 1), paw - 84 + abs(i - 1) * 9, 34),
                    (24, 34, 32),
                )
    ell("Nose", "head", "1D1516", (0, -478, 654), (37, 25, 23))
    ell("Bridge", "head", ivory, (0, -435, 652), (55, 41, 29))
    ell("Fan_mount", "tail", copper, (0, 276, 449), (123, 96, 94))
    # Nine axes, fanned in the rear plane. The sleeves flare as spacing widens.
    for i in range(9):
        t = math.radians((i - 4) * 19)
        unit = cq.Vector(math.sin(t), 0.51, math.cos(t)).normalized()

        def ray(distance):
            return (cq.Vector(0, 270, 432) + unit * distance).toTuple()

        g = "tail" + str(i)
        joint(g, ray(94), "tail")
        rod("Pin_" + g, g, tea, ray(65), ray(192), 10, 22)
        rod("Ferrule_" + g, g, copper, ray(118), ray(168), 16, 23)
        radii = [23, 31, 39, 47, 55, 62, 67, 65]
        for k in range(7):
            rod(
                "Band_" + g + "_" + str(k),
                g,
                red if k % 2 == 0 else buff,
                ray(168 + 60 * k),
                ray(228 + 60 * k),
                radii[k],
                radii[k + 1],
            )
        # The cream hemisphere ends the final red ring.
        part("Tip_" + g, g, ivory, cq.Solid.makeSphere(65, ray(588), unit, 0, 90))


def export():
    # One mesh stream and one joint table are baked into the offline viewer.
    # Both come from the exact solids sent to the STEP writer.
    data = bytearray()
    for row, shape in zip(parts, shapes):
        points, faces = shape.tessellate(0.65, 0.26)
        xyz = np.asarray([p.toTuple() for p in points])
        vertex, ids = np.unique(
            np.rint(xyz * 10).astype("<i2"), axis=0, return_inverse=True
        )
        idx = ids.reshape(-1)[np.asarray(faces)]
        idx = idx[np.all(np.diff(np.sort(idx, axis=1), axis=1) != 0, axis=1)]
        assert np.max(abs(xyz)) < 3200 and len(vertex) < 65536 and len(idx)
        data.extend(vertex.tobytes())
        data.extend(idx.astype("<u2").tobytes())
        row.extend([len(vertex), idx.size])
    with (out / "parts.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["part", "hex", "joint", "vertices", "indices"])
        writer.writerows(parts)
    (out / "mesh.gz").write_bytes(gzip.compress(bytes(data), mtime=0))
    (out / "joints.json").write_text(json.dumps(rig, indent=2) + "\n")
    assembly.export(str(out / (name + ".step")), write_pcurves=False)
    print(name, len(parts), "parts", len(rig), "joints")


if __name__ == "__main__":
    (derby if name == "Derby" else foxy)()
    export()
