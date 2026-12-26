"""Riff Jester · Amp Cruiser R8 / all dimensions in mm.
Vendor equipment and propulsion are packaging envelopes. Never fabricate a prop from this file.
Coordinates on drawing: X right in nose view, Y aft, Z from tire contact."""

import cadquery as q, math as m, csv, json
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "mechanical"
for d in ["panels", "preview"]:
    (P / d).mkdir(exist_ok=True, parents=True)
A = q.Assembly(name="Riff_R8")
tab = []
poses = []
names = set()
ink = "19172B"
dark = "292743"
metal = "645E86"
shell = "423567"
grape = "7113C5"
violet = "921BF5"
cyan = "15E5FF"
pink = "FF23C9"
gold = "FFAC19"
tire = "11111E"
white = "CFEFFF"


def box(x, y, z, w, d, h, r=0, ax="Y"):
    b = q.Workplane("XY").box(w, d, h)
    if r:
        b = b.edges("|" + ax).chamfer(r)
    return b.translate((x, y, z))


def cyl(x, y, z, r, h, ax="Y", ri=0):
    v = dict(X=(1, 0, 0), Y=(0, 1, 0), Z=(0, 0, 1))[ax]

    def part(rad, l):
        return q.Workplane(
            obj=q.Solid.makeCylinder(
                rad, l, tuple(a - b * l / 2 for a, b in zip((x, y, z), v)), v
            )
        )

    return part(r, h).cut(part(ri, h + 3)) if ri else part(r, h)


def oval(x, z, a, b, thick):
    return q.Workplane("YZ", origin=(x - thick / 2, 0, z)).ellipse(a, b).extrude(thick)


def taper(x, y, z, r1, r2, h, sgn):
    return q.Workplane(obj=q.Solid.makeCone(r1, r2, h, (x, y, z), (0, sgn, 0)))


def add(n, obj, c, group="body", flat=""):
    s = obj.val() if isinstance(obj, q.Workplane) else obj
    assert n not in names and s.isValid() and s.Volume() > 0, n
    names.add(n)
    A.add(s, name=n, color=q.Color(*(int(c[j : j + 2], 16) / 255 for j in (0, 2, 4))))
    b = s.BoundingBox()
    tab.append(
        [
            n,
            c,
            group,
            *[round(i, 3) for i in (b.xlen, b.ylen, b.zlen, s.Volume() / 1e3)],
            flat,
        ]
    )
    s.exportStl(
        str(P / "preview" / (n + ".stl")),
        tolerance=0.22,
        angularTolerance=0.19,
        relative=False,
    )
    if flat:
        t = s
        if flat == "XZ":
            t = t.rotate((0, 0, 0), (1, 0, 0), 90)
        if flat == "YZ":
            t = t.rotate((0, 0, 0), (0, 0, 1), -90).rotate((0, 0, 0), (1, 0, 0), 90)
        bb = t.BoundingBox()
        t = t.translate((-bb.xmin, -bb.ymin, -bb.zmin))
        f = str(P / "panels" / n)
        t.exportStep(f + ".step")
        t.exportStl(f + ".stl", tolerance=0.025, angularTolerance=0.06, relative=False)
        q.exporters.exportDXF(
            q.Workplane("XY").add(t).section(bb.zlen * 0.5), f + ".dxf"
        )


def many(n, ls, c, g="body"):
    add(n, q.Compound.makeCompound([s.val() for s in ls]), c, g)


def spin(s, d):
    return s.rotate((0, 0, 0), (0, 0, 1), d)


# 366 x 194 x 376 clear acoustic cells, 12 mm septum, 12 mm perimeter.
for z, n in [(186, "sole"), (574, "roof")]:
    add("A_" + n, box(0, 0, z, 760, 424, 12), dark, "board", "XY")
for i in [-1, 1]:
    add("A_bulk_" + str(i), box(i * 189, 0, 380, 12, 400, 376), shell, "board", "YZ")
add("A_septum", box(0, 0, 380, 366, 12, 376), dark, "board", "XZ")
for h, n in [(-1, "fore"), (1, "aft")]:

    def disc(x, d, z, r, t, ri=0):
        return cyl(x, h * d, z, r, t, "Y", ri)

    b = box(0, h * 206, 380, 760, 12, 376).cut(disc(0, 206, 380, 142.5, 18))
    fast = []
    for k in range(8):
        a = m.radians(k * 45 + 22.5)
        x = 156 * m.cos(a)
        z = 380 + 156 * m.sin(a)
        b = b.cut(disc(x, 206, z, 2.7, 18))
        fast.append(disc(x, 224, z, 4, 3))
    for l in [-1, 1]:
        x = l * 261
        b = b.cut(disc(x, 206, 501, 36, 18))
        key = n + str(l)
        add("T_body" + key, disc(x, 191, 501, 35.6, 42), ink, "drivers")
        add("T_flange" + key, disc(x, 216, 501, 40, 8), metal, "drivers")
        add("T_horn" + key, disc(x, 221, 501, 35, 4), tire, "drivers")
        add("T_trim" + key, disc(x, 224, 501, 35, 3, 31), gold, "drivers")
        add("T_tip" + key, taper(x, h * 223, 501, 14, 2, 18, h), gold, "drivers")
        add("T_glint" + key, disc(x, 224, 501, 20, 3, 17), metal, "drivers")
        # display strips and corner protection
        add("V_" + key, box(350 * l, h * 220, 380, 48, 16, 352, 16), shell)
        add("L_" + key, box(350 * l, h * 230, 380, 13, 6, 247, 6), cyan, "glow")
        for dz in [-138, 138]:
            add(
                "guard" + key + str(dz),
                box(350 * l, h * 232, 380 + dz, 60, 16, 64, 12),
                gold,
            )
        add("meter" + key, box(260 * l, h * 219, 353, 119, 14, 145, 15), ink)
        many(
            "bands" + key,
            [
                box(260 * l + i * 14, h * 228, 307 + 8 * j, 10, 4, 5, 1)
                for i, num in enumerate([3, 6, 10, 4, 8, 13, 9], -3)
                for j in range(num)
            ],
            pink,
            "glow",
        )
        add("skirt" + key, box(l * 256, h * 224, 246, 124, 24, 44, 14), grape)
        add("rail" + key, box(l * 256, h * 238, 245, 81, 5, 8, 3), cyan, "glow")
    add("A_" + n, b, ink, "board", "XZ")
    # 12 inch driver depth reserve, fascia and surround
    add("W_basket" + n, taper(0, h * 120, 380, 78, 141, 92, h), metal, "drivers")
    add("W_rim" + n, disc(0, 217.2, 380, 164.5, 10.4, 141), tire, "drivers")
    add("W_cone" + n, taper(0, h * 212, 380, 141, 49, 10, h), dark, "drivers")
    add("W_skin" + n, disc(0, 217, 380, 141, 10, 126), ink, "drivers")
    add("W_dust" + n, disc(0, 225, 380, 49, 6), tire, "drivers")
    add("W_trim" + n, disc(0, 228.5, 380, 49, 2, 46), metal, "drivers")
    for j in range(8):
        add(
            "W_ripple" + n + str(j),
            disc(0, 221 - j * 0.75, 380, 57 + j * 9, 1.4, 55 + j * 9),
            shell,
            "drivers",
        )
    add(
        "W_surround" + n,
        q.Solid.makeTorus(134, 8, (0, h * 223, 380), (0, 1, 0)),
        tire,
        "drivers",
    )
    many("W_studs" + n, fast, gold, "drivers")
    add("W_glow" + n, disc(0, 224, 380, 150, 6, 144), cyan, "glow")
    add("W_halo" + n, disc(0, 222, 380, 177, 20, 165), grape)
    add("W_lamp" + n, disc(0, 234, 380, 175, 4, 168), pink, "glow")
    add("W_line" + n, disc(0, 216, 380, 182, 8, 179), gold)
    add("V_base" + n, box(0, h * 221, 184, 434, 28, 23, 8), metal)
    add("L_base" + n, box(0, h * 238, 184, 141, 6, 10, 3), cyan, "glow")
# Side pods with 6 x 9 three way plates
for i, side in [(-1, "portView"), (1, "starView")]:
    b = box(i * 374, 0, 380, 12, 400, 376).cut(oval(i * 374, 394, 109.1, 75.25, 20))
    for j in [-1, 1]:
        for k in [-1, 1]:
            b = b.cut(cyl(i * 374, j * 82.4, 394 + k * 60.65, 2.5, 18, "X"))
    add("A_" + side, b, dark, "board", "YZ")
    add("O_basket" + side, oval(i * 339, 394, 108, 74, 82), metal, "drivers")
    add("O_cover" + side, oval(i * 388, 394, 129.5, 96, 16), ink, "drivers")
    add("O_silk" + side, oval(i * 397, 394, 106, 73, 4), shell, "drivers")
    add(
        "O_lamp" + side,
        oval(i * 398, 394, 119, 84, 4).cut(oval(i * 398, 394, 114, 79, 9)),
        violet,
        "glow",
    )
    add("O_glint" + side, oval(i * 402, 394, 56, 27, 9), tire, "drivers")
    for j in [-1, 1]:
        add(
            "O_high" + side + str(j),
            cyl(i * 410, 24 * j, 394, 17 if j == 1 else 12, 7, "X"),
            gold,
            "drivers",
        )
        add(
            "rib" + side + str(j),
            box(i * 388, 168 * j, 380, 16, 45, 352, 14, "X"),
            grape,
        )
        add(
            "rib_lamp" + side + str(j),
            box(i * 398, 168 * j, 380, 5, 8, 251, 3, "X"),
            pink,
            "glow",
        )
    add("rail" + side, box(i * 389, 0, 533, 18, 257, 28, 9, "X"), ink)
    add("rail_lamp" + side, box(i * 399, 0, 533, 6, 215, 8, 3, "X"), cyan, "glow")
    add("amp" + side, box(i * 240, 0, 383, 70, 282, 210, 12, "X"), metal, "electronics")
    for j in [-1, 1]:
        key = side + str(j)
        add("fork" + key, box(i * 293, 138 * j, 127, 24, 64, 106, 10, "X"), grape)
        add("axle" + key, cyl(i * 319, 138 * j, 88, 15, 76, "X"), metal)
        add("Tire" + key, cyl(i * 350, 138 * j, 88, 87, 82, "X", 62), tire, "wheels")
        add("Hub" + key, cyl(i * 350, 138 * j, 88, 62, 82, "X", 15), dark, "wheels")
        add("L_wheel" + key, cyl(i * 394, 138 * j, 88, 61, 6, "X", 55), pink, "glow")
        add("Bearing" + key, cyl(i * 394, 138 * j, 88, 40, 6, "X"), grape, "wheels")
        add("Cap" + key, cyl(i * 400, 138 * j, 88, 22, 7, "X"), gold, "wheels")
        many(
            "Tread" + key,
            [
                box(i * 350, 138 * j, 86.7 + 88, 80, 13, 2, 0, "X").rotate(
                    (0, 138 * j, 88), (1, 138 * j, 88), a
                )
                for a in range(0, 360, 20)
            ],
            ink,
            "wheels",
        )
# top load deck + isolated electronics bay
add("deck", box(0, 0, 590, 808, 470, 20, 30, "Z"), shell)
add("lower", box(0, 0, 604, 600, 424, 8, 42, "Z"), grape)
add("upper", box(0, 0, 660, 600, 424, 8, 42, "Z"), dark)
add("FCC", box(0, 0, 630, 128, 95, 44, 5, "Z"), metal, "electronics")
add("battery", box(0, 0, 718, 338, 239, 96, 12, "Z"), ink, "electronics")
add("tray", box(0, 0, 667, 392, 279, 6, 6, "Z"), metal)
for i in [-1, 1]:
    add("band" + str(i), box(i * 119, 0, 768, 41, 254, 4, 1, "Z"), gold)
    for j in [-1, 1]:
        add(
            "strap" + str(i) + str(j),
            box(i * 119, j * 125, 718, 41, 4, 96, 1, "Y"),
            gold,
        )
        add(
            "post" + str(i) + str(j),
            box(i * 208, j * 59, 721, 22, 32, 114, 6, "Y"),
            grape,
        )

# Self-contained removable compute bridge. Pack access requires bridge removal.
add("bridge",box(0,0,781,440,376,6,12,"Z"),metal)
add("lid",box(0,0,996,440,376,6,12,"Z"),grape)
for i in [-1,1]:
    add("side"+str(i),box(218*i,0,888.5,4,350,209,4,"X"),dark)
    add("face"+str(i),box(0,185*i,888.5,410,6,209,8),ink)
    for j in [-1,1]:
        add("vent"+str(i)+str(j),box(j*106,i*189,901,162,2,12,4),cyan,"glow")
        add("bus"+str(i)+str(j),box(i*232,138*j,711,72,76,39,3),metal,"electronics")
    add("Grip"+str(i),box(0,i*59,1015,432,32,32,12),ink)
    add("GripL"+str(i),box(0,i*76.5,1015,288,3,7,2),cyan,"glow")
    add("WiFi"+str(i),box(178*i,140,1050,16,17,102,4),metal,"electronics")
    add("Amp"+str(i),box(251*i,0,711,64,166,42,4),grape,"electronics")
add("GNSS",box(0,145,1012,70,60,26,6,"Z"),white,"electronics")
add("BMS",box(0,162,711,140,52,42,5,"Z"),gold,"electronics")
add("PDB",box(0,-162,711,140,52,42,5,"Z"),gold,"electronics")
for name,x,y,z,w,d,h,c in [
 ("RTX3060",0,-124,857,323,56,140,violet),("PEG_Cables",44,-124,958,137,61,60,gold),
 ("Riser",0,-74,802,179,38,35,metal),("Mini_ITX",-109,59,795,170,170,20,grape),
 ("CPU",-109,54,852,122,123,94,cyan),("DC_ATX",101,92,820,175,105,72,gold),
 ("Pi5",68,-3,805,93,65,41,grape),("SSD",153,-2,801,58,78,33,metal),
 ("FPV_Encoder",64,72,887,94,66,44,cyan),("AccessPoint",151,72,893,71,83,51,violet),
 ("Audio_DSP",71,0,864,114,54,35,pink),("RC_Modem",-119,73,932,126,95,49,metal),
 ("FanL",-108,163,872,118,24,118,dark),("FanR",108,163,872,118,24,118,dark)]:
    add(name,box(x,y,z,w,d,h,2),c,"electronics")
add("Cam", box(0, -254, 629, 106, 56, 58, 11), tire, "electronics")
add("Pedestal", box(0, -219, 629, 99, 14, 58, 6), grape)
add("Gimbal", cyl(0, -290, 626, 30, 19), metal, "electronics")
add("Lens", cyl(0, -302, 626, 24, 6), ink, "electronics")
add("Lens_LED", cyl(0, -306, 626, 20, 3, "Y", 16), cyan, "glow")
# Spokes and propeller reference silhouettes. No airfoil or tooling data.
R = 1600.0
Z = 738.0
r = 546.1
for j in range(8):
    ang = 22.5 + j * 45
    suffix = f"{j + 1:02}"
    theta = m.radians(ang)
    sg = 1 if j % 2 else -1
    x = R * m.cos(theta)
    y = R * m.sin(theta)
    poses.append([x, y, Z, sg])

    def radial(n, ob, color, kind="rig"):
        add(n + suffix, spin(ob, ang), color, kind)

    radial("tube", cyl(833, 0, 632, 25, 1410, "X", 22.5), ink)
    for x0 in (158, 208, 308, 1463):
        radial(
            "collar" + str(x0),
            cyl(x0, 0, 632, 29, 30, "X", 25),
            gold if x0 != 308 else grape,
        )
    radial(
        "wire",
        box(891, 0, 658.5, 1110, 8, 3),
        cyan if j in [5, 6] else violet,
        "glowarm",
    )
    radial(
        "pod",
        box(R - 23, 0, 632, 150, 104, 78, 20, "Z").cut(
            cyl(R - 73, 0, 632, 25, 65, "X")
        ),
        dark,
    )
    radial("motor", cyl(R, 0, 695, 52, 48, "Z"), ink)
    radial("rim", cyl(R, 0, 706, 54, 11, "Z", 52), grape)
    radial("led", cyl(R, 0, 687, 54, 6, "Z", 52), pink if j < 4 else cyan, "glowarm")
    radial("shaft", cyl(R, 0, 729, 24, 20, "Z"), metal)
    radial("boss", cyl(R, 0, 747, 29, 16, "Z"), gold)
    for offset in [0, 180]:
        blade = q.Workplane("YZ")
        last = 0
        for t, w, c, rot in [
            (25, 14, 0, 24),
            (85, 36, 0, 19),
            (194, 42, 4, 14),
            (330, 36, 9, 10),
            (503, 28, 21, 7),
            (545, 6, 24, 5),
        ]:
            blade = (
                blade.workplane(offset=t - last)
                .center(c * sg, 0)
                .ellipse(w, 5, rotation_angle=rot * sg)
                .center(-c * sg, 0)
            )
            last = t
        blade = spin(blade.loft(ruled=True), offset + ang + sg * 34).translate(
            (x, y, Z)
        )
        add("blade" + str(offset) + "_" + suffix, blade, "36334B", "rotor" + suffix)
# Off-grid daughterboard inside the existing compute pod
add("RF_Carrier",box(0,145,938,75,46,1.6),"0D8778","electronics")
add("RF_Digi_TH",box(-3,145,947,28,34,16),ink,"electronics")
add("RF_Header",box(-30,145,944,6,23,10),gold,"electronics")
add("RF_IF",box(26,145,944,20,32,10),gold,"electronics")
# Separate ventral cassette. Lower shutter translates +155 X, gravity only.
add("PrizeCell",box(0,0,137,150,134,86).cut(box(0,0,132,140,124,88)),grape,"hatch")
add("PrizeShutter",box(0,0,90,150,134,6,4,"Z"),gold,"hatch")
add("PrizeParcel",box(0,0,111,104,88,36,7,"Z"),pink,"hatch")
for j in [-1,1]:
    add("PrizeGuide"+str(j),box(77.5,71*j,92,307,8,22),metal,"hatch")
    add("PrizeSill"+str(j),box(77.5,63*j,84,307,8,4),ink,"hatch")
    add("PrizeSensor"+str(j),box(77.5+j*77.5,71*j,111,18,8,14),cyan,"hatch")
add("PrizeDriveReserve",box(157,0,137,151,76,66,6,"Z"),tire,"hatch")
add("PrizeLock",box(-88,0,110,24,27,42),metal,"hatch")
add("PrizeLookDown",box(-138,0,147,52,58,66,6,"Z"),dark,"electronics")
add("PrizeLens",cyl(-138,0,109,18,10,"Z"),cyan,"electronics")
print("Saving assembly", len(tab), flush=True)
with (P / "parts.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(["name", "hex", "group", "width", "depth", "height", "cm3", "plane"])
    w.writerows(tab)
(P / "rotors.json").write_text(json.dumps(poses, indent=1))
A.export(str(P / "Riff-Deck.step"))
print("OK")
