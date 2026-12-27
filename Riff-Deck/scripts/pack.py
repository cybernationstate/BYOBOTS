"""Bake product CAD and the fixed-memory controller into the field console."""

from pathlib import Path
import gzip, base64, csv, sys, json, numpy as np

r = Path(__file__).resolve().parents[1]
p = Path(sys.argv[1]) if len(sys.argv) > 1 else r
typ = json.loads((p / "product.json").read_text())["profile"]
w = r / "web"
assets = r / "assets"


def encode(src):
    return base64.b64encode(src).decode()


def compress(src):
    return encode(gzip.compress(src, compresslevel=6, mtime=0))


m = p / "mechanical"
if typ != 2:
    rows = list(csv.DictReader((m / "parts.csv").open()))
    index = [
        [
            row["part"],
            row["hex"],
            row["joint"],
            int(row["vertices"]),
            int(row["indices"]),
        ]
        for row in rows
    ]
    mesh = encode((m / "mesh.gz").read_bytes())
else:
    meshdir = m / "preview"
    buf = bytearray()
    index = []
    for row in csv.DictReader((m / "parts.csv").open()):
        name = row.get("part") or row["name"]
        kind = row.get("kind") or row["group"]
        rec = np.fromfile(
            meshdir / (name + ".stl"),
            offset=84,
            dtype=[("n", "<f4", 3), ("points", "<f4", (3, 3)), ("a", "<u2")],
        )
        v = rec["points"].reshape(-1, 3)
        xyz, idx = np.unique(np.rint(v * 10).astype("<i2"), axis=0, return_inverse=True)
        idx = idx.reshape(-1, 3)
        if len(idx) > 550:
            import fast_simplification

            v2, i2 = fast_simplification.simplify(
                xyz.astype("float64"),
                idx.astype("int32"),
                target_count=min(2600, max(460, int(len(idx) * 0.24))),
                agg=6,
            )
            if len(i2) > 32:
                xyz = np.round(v2).astype("<i2")
                idx = i2
        idx = idx[np.all(np.diff(np.sort(idx, axis=1), axis=1) != 0, axis=1)]
        assert len(xyz) < 65536 and np.max(np.abs(v)) < 3200
        buf += xyz.tobytes() + idx.astype("<u2").tobytes()
        index.append([name, row["hex"], kind, len(xyz), idx.size])
    mesh = compress(buf)
read = lambda key: json.loads((assets / key).read_text())
palette = [
    [
        "Derby",
        "1000 mm / Quad skates",
        "42ebf6",
        "0a4955",
        "Skate lab",
        "Skate",
        "Lean & pitch",
    ],
    [
        "FoxyBot",
        "Red panda / Nine tails",
        "ffb671",
        "713422",
        "Gait lab",
        "Walk",
        "Side & height",
    ],
    [
        "Riff-Deck",
        "R8 / Octocopter",
        "c697ff",
        "32204c",
        "Flight lab",
        "Pitch & roll",
        "Yaw & lift",
    ],
][typ]
data = dict(
    type=typ,
    theme=palette,
    axes=read("axes.json")[typ],
    deck=read("deck.json")[typ],
    fables=read("fables.json"),
    index=index,
    math=encode((assets / "math.wasm").read_bytes()),
    core=encode((w / "core.wasm").read_bytes()),
    rotors=json.loads((m / "rotors.json").read_text()) if typ == 2 else [],
)
html = (w / "index.html").read_text()
if typ != 2:

    def url(key):
        return "data:image/jpeg;base64," + encode(
            (p / "design" / (key + ".jpg")).read_bytes()
        )

    data.update(
        rig=json.loads((m / "joints.json").read_text()),
        badge=url("CyberNation"),
        setting=url(["Rink", "Forest"][typ]),
        sheet=url("Character"),
    )

icon = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 82 82"><rect width="82" height="82" rx="24" fill="#@@ACCENT@@"/><rect x="8" y="20" width="66" height="43" rx="16" fill="#071320"/><path d="M26 35V47M56 35V47" stroke="#@@ACCENT@@" stroke-width="10" stroke-linecap="round"/><path fill="#ffae3d" d="M33 0H49V11L45 15H37L33 11Z"/></svg>'''.replace("@@ACCENT@@", palette[2])
for k, v in dict(
    ICON=encode(icon.encode()),
    WORDMARK=(w / "wordmark.svg").read_text().strip(),
    QR=(
        "\n".join((w / f).read_text() for f in ["qrcode.js", "jsQR.js"])
        if typ == 2
        else ""
    ),
    FIELD=(w / "field.js").read_text(),
    BANK=compress((assets / "channels.json").read_bytes()),
    NAME=palette[0],
    ACCENT=palette[2],
    SHADE=palette[3],
    FONT=encode((w / "space-grotesk-latin-700-normal.woff2").read_bytes()),
    CSS=(w / "style.css").read_text(),
    THREE=(w / "three.min.js").read_text(),
    JS=(w / "console.js").read_text(),
    SCENE=(w / "scene.js").read_text(),
    DATA=json.dumps(data, separators=(",", ":")).replace("</", "<\\/"),
    MESH=mesh,
    LICENSE="\n".join(
        (w / f).read_text()
        for f in ["THREE-LICENSE", "space-grotesk-LICENSE", "jsQR-LICENSE"]
    ),
).items():
    html = html.replace("@@" + k + "@@", v)
html = (
    html.replace("@@ACCENT@@", palette[2])
    .replace("@@SHADE@@", palette[3])
    .replace(
        "@@FONT@@", encode((w / "space-grotesk-latin-700-normal.woff2").read_bytes())
    )
)
(p / "Console.html").write_text(html)
print(p, len(html), len(index))
