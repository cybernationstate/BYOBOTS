"""Screen static hover against the published 54 V stand table. All outputs are estimates."""

import json, math, csv
from pathlib import Path

P = Path(__file__).resolve().parents[1]


def read(name):
    return list(csv.DictReader((P / "assets" / name).open()))


mass = read("mass.csv")
total = sum(int(r["count"]) * float(r["kg_each"]) for r in mass)
cg = (
    sum(int(r["count"]) * float(r["kg_each"]) * float(r["cg_z_mm"]) for r in mass)
    / total
)
bench = [{k: float(v) for k, v in row.items()} for row in read("lift.csv")]


def interp(key, x, desired):
    for a, b in zip(bench, bench[1:]):
        if a[key] <= x <= b[key]:
            return a[desired] + (x - a[key]) / (b[key] - a[key]) * (
                b[desired] - a[desired]
            )
    raise ValueError(f"Outside stand data: {key}={x}")


def assess(kg, delivery=0.90, aux=550):
    # delivery is a scenario assumption for loss of lift at a fixed table point.
    equiv = 1000 * kg / (8 * delivery)
    point = {
        k: round(interp("g", equiv, k), 3)
        for k in ["in_w", "out_w", "rpm", "amp", "nm"]
    }
    power = point["in_w"] * 8 + aux
    return dict(
        mass=round(kg, 3),
        delivery=delivery,
        axis_kgf=round(kg / 8, 4),
        equivalent_g=round(equiv, 1),
        per_axis=point,
        total_w=round(power, 1),
        nominal_A=round(power / 53.2, 1),
        minutes70pct=round(60 * 0.7 * 53.2 * 30 / power, 2),
        within_45A_design_and_2130W_motor=point["amp"] < 45 and point["out_w"] < 2130,
    )


if __name__ == "__main__":
    poses = json.loads((P / "mechanical/rotors.json").read_text())
    gap = min(math.dist(a[:2], b[:2]) for a in poses for b in poses if a != b) - 1092.2
    clearance = 1600 - 546.1 - math.hypot(415, 310)
    limit = min(interp("out_w", 2130, "g"), interp("amp", 45, "g")) * 0.001
    assert (
        gap > 110
        and clearance > 300
        and abs(sum(x[3] for x in poses)) < 1e-6
        and len(poses) == 8
    )
    # preserve a failed screen
    o = dict(
        swept_mm=round(2 * max(r[0] for r in poses) + 1092.2, 2),
        gap_mm=round(gap, 2),
        body_radial_bound_mm=round(clearance, 2),
        mass_kg=round(total, 3),
        symmetric_z_estimate_mm=round(cg, 1),
        cells_net_L=round(0.366 * 0.194 * 0.376 * 1000 - 1.1, 3),
        axis_rating_intersection_kgf=round(limit, 3),
        static_screen_ratio_at_90=round(8 * 0.90 * limit / total, 3),
        screen=[
            assess(total, 1),
            assess(total),
            assess(total+3),
            assess(110),
            assess(total, 0.90, 1200),
        ],
    )
    s = json.dumps(o, indent=2)
    print(s)
    (P / "verification/hover.json").write_text(s + "\n")
