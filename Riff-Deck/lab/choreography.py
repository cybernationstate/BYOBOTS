"""Add the R4 skate and tail channels to a base motion set. Idempotent."""

import csv
import json
import math
from pathlib import Path


def upgrade(profiles, decks):
    profiles[0] = (
        profiles[0][:17]
        + [
            "Left front axle",
            "Right front axle",
            "Left rear axle",
            "Right rear axle",
            "Axle override",
        ]
        + [
            f"{foot} {axis}"
            for foot in ("Left", "Right")
            for axis in ("stride", "knee lift", "skate yaw")
        ]
    )
    profiles[1] = profiles[1][:23] + [f"Tail {i} trim" for i in range(1, 10)]
    profiles[1][6] = "Fan sweep"
    profiles[1][9] = "Fan lift"
    for n, base in enumerate([22, 23]):
        for motion in decks[n].values():
            for frame in motion["frames"]:
                if len(frame) == base:
                    frame.extend([0] * (len(profiles[n]) - base))
                assert len(frame) == len(profiles[n])
    # Ease both ends to neutral. Travel, rhythm and footwork are distinct.
    for mode, (key, label) in enumerate(
        [
            ("rink-step", "Rink two-step"),
            ("slalom", "Disco slalom"),
            ("toe-jam", "Toe jam"),
            ("fan-wave", "Bamboo wave"),
            ("fan-bloom", "Nine-tail bloom"),
        ]
    ):
        kind = int(mode >= 3)
        frames = []
        for i in range(161):
            u = i / 160
            env = min(1, min(u, 1 - u) * 8)
            env = 0.5 - 0.5 * math.cos(math.pi * env)
            a = u * 8 * math.pi
            s, c = math.sin(a), math.cos(a)
            q = [0.0] * len(profiles[kind])
            if not kind:
                q[0:7] = [
                    [
                        0.16 * c,
                        0.63 * s,
                        0.22 * s,
                        0.15 * c,
                        -0.5 * s,
                        0.12 * c,
                        0.44 * c,
                    ],
                    [0.52, 0.88 * s, 0.76 * s, 0.28, 0.58 * s, 0.1 * c, -0.72 * s],
                    [0, 0.39 * s, 0, 0.25 * s * s, -0.4 * c, 0.21 * c, 0.66 * s],
                ][mode]
                for foot, sign in enumerate([-1, 1]):
                    arm, leg = 7 + 5 * foot, 22 + 3 * foot
                    beat = sign * s
                    q[arm : arm + 5] = [
                        0.57 * beat,
                        0.53 + 0.39 * sign * c,
                        0.46 + 0.36 * beat,
                        sign * c,
                        0.12,
                    ]
                    q[leg : leg + 3] = [
                        [0.76 * beat, 0.95 * max(0, sign * c), 0.3 * sign * c],
                        [0.49 * beat, 0.41 * max(0, -beat), 0.7 * s],
                        [0.21 * sign * c, 0.97 * max(0, beat), 0.78 * sign * c],
                    ][mode]
            else:
                q[4], q[5], q[6], q[9] = 0.47 * s, 0.24 * c, -0.24 * s, 0.22 * c
                for j in range(9):
                    q[23 + j] = (
                        math.sin(a * 0.5 - j * 0.65)
                        if mode == 3
                        else (j - 4) * 0.25 * (0.5 - 0.5 * c)
                    )
            frames.append(
                [round(x * env, 3) if abs(x * env) > 0.0005 else 0 for x in q]
            )
        decks[kind][key] = dict(
            name=label,
            source=["Derby · skate dance", "FoxyBot · tail fan"][kind],
            fps=20,
            frames=frames,
        )
    return profiles, decks


def save(root, profiles, decks):
    upgrade(profiles, decks)
    for name, obj in [("axes", profiles), ("deck", decks)]:
        (root / "assets" / f"{name}.json").write_text(
            json.dumps(obj, separators=(",", ":"))
        )
    profile = json.loads((root / "product.json").read_text())["profile"]
    with (root / "docs/Maneuvers.csv").open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            ["id", "caption", "source or interpretation", "fps", "frames", "seconds"]
        )
        for k, m in decks[profile].items():
            out.writerow(
                [
                    k,
                    m["name"],
                    m["source"],
                    m["fps"],
                    len(m["frames"]),
                    round(len(m["frames"]) / m["fps"], 3),
                ]
            )


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    save(
        root,
        *(
            json.loads((root / "assets" / n).read_text())
            for n in ["axes.json", "deck.json"]
        ),
    )
