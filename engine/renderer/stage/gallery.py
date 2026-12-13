"""Pump gallery with removable near wall, busbars, task lights and control desk."""

from math import cos

from kit import (
    beam,
    box,
    cyl,
    dark,
    glass,
    inscription,
    ivory,
    light,
    mat,
    navy,
    rubber,
    scene,
    silver,
    steel,
    teal,
)
from northwell import (
    alert,
    brass,
    concrete,
    front,
    ice,
    lit,
    ochre,
    orange,
    pin,
    saffron,
    slate,
)


def hall(evaluate, fps, length):
    deck = mat("475967", 0.32, 0.48, 5)
    box("Deck", (-3, 0, -0.078), (35, 18, 0.15), deck)
    box("Soffit", (-3, 0, 4.52), (35, 10, 0.21), slate)
    box("Back", (-3, 3.8, 2.2), (35, 0.32, 4.5), concrete)
    box("Smoke partition", (-14, 0, 2.21), (0.25, 8, 4.5), navy)
    for y in [-0.67, 1.52]:
        box("Guide", (-3, y, 0.003), (35, 0.053, 0.005), saffron)
        box("Gutter", (-3, y - 0.091, 0.002), (35, 0.058, 0.004), rubber)
    for i in range(-14, 10):
        box("Joint", (i, -0.41, 0.001), (0.012, 10, 0.003), dark)
    for i in range(-13, 10, 3):
        box("Pillar", (i, 3.11, 2.21), (0.32, 0.68, 4.47), navy)
        box("Foot", (i, 3, 0.43), (0.51, 0.89, 0.86), ochre)
        box("Batten", (i, 2.744, 2.35), (0.11, 0.11, 1.18), ice)
        box("Truss", (i, 0, 4.02), (0.26, 9, 0.33), steel)
        beam("Strut", (i, 2.98, 2.98), (i, 1.7, 4.07), 0.077, steel)
        for y in (1, -2.1):
            box("Luminaire", (i + 1.5, y, 3.86), (2.57, 0.32, 0.11), dark)
            box("Louver", (i + 1.5, y, 3.793), (2.36, 0.27, 0.03), ice)
        if i % 2 == 0:
            box(
                "Glass",
                (i + 1.5, 3.51, 2.46),
                (2.42, 0.09, 2.23),
                mat("70bacf", glow=1.12),
            )
            for z in range(7):
                box(
                    "Shade", (i + 1.5, 3.39, 1.41 + z * 0.35), (2.42, 0.11, 0.08), slate
                )
            for x in (-0.88, 0, 0.88):
                box("Frame", (i + 1.5 + x, 3.41, 2.42), (0.039, 0.08, 2.32), navy)
        else:
            for j in range(3):
                x = i + 0.74 + j * 0.78
                box("Cabinet", (x, 3.05, 1.16), (0.74, 0.67, 2.32), teal, r=0.026)
                box("Lid", (x, 2.702, 1.08), (0.65, 0.04, 2), slate, r=0.019)
                for k in range(6):
                    box(
                        "Intake", (x, 2.67, 0.31 + k * 0.079), (0.54, 0.022, 0.03), dark
                    )
                box("Gauge", (x, 2.67, 1.61), (0.39, 0.042, 0.28), glass)
                for k in range(3):
                    cyl(
                        "Light",
                        (x - 0.15 + k * 0.15, 2.615, 1.28),
                        0.026,
                        0.061,
                        lit if k == 1 else ice,
                        rot=front,
                    )
        if i < 4:
            for z in (0.54, 1.04):
                beam("Handrail", (i, 1.92, z), (i + 3, 1.92, z), 0.024, saffron)
            for x in (i, i + 1.5):
                beam("Post", (x, 1.92, 0.01), (x, 1.92, 1.04), 0.035, saffron)
    for y, z, r, m in [
        (2.39, 3.42, 0.18, orange),
        (2.01, 3.64, 0.117, silver),
        (-1.22, 4.17, 0.23, teal),
        (2.61, 0.91, 0.23, steel),
    ]:
        beam("Feed", (-14, y, z), (11, y, z), r, m)
        for i in range(-14, 12, 2):
            beam("Clamp", (i, y, z), (i + 0.11, y, z), r + 0.052, brass)
    for i in (-8, -2, 4):
        box("Bay sign", (i, 1.59, 2.62), (2.12, 0.071, 0.66), dark)
        inscription(
            "Wayfinding", "LIFT    04   >", (i, 1.54, 2.625), front, 0.242, ivory
        )
        for x in (-0.84, 0.84):
            beam("Support", (i + x, 1.61, 2.9), (i + x, 1.61, 4), 0.017, steel)
    for x in (-8, -2, 4):
        for j in range(7):
            box(
                "Floor marking",
                (x + j * 0.145, -1.45, 0.013),
                (0.072, 0.61, 0.009),
                saffron,
                rot=(0, 0, -0.48),
            )
    # Controls face the crew at +X.
    box("Console", (3.97, 0.46, 0.54), (0.49, 1.97, 1.02), navy, r=0.049)
    box("Deck", (3.951, 0.46, 1.015), (0.71, 2.04, 0.11), steel, r=0.031)
    for i in range(2):
        y = i - 0.06
        box("Display", (4.117, y, 1.32), (0.086, 0.95, 0.56), dark, r=0.023)
        box("Blue glass", (4.059, y, 1.32), (0.01, 0.883, 0.5), glass)
        for j in range(15):
            h = 0.097 + 0.05 * cos(j * 0.64)
            box(
                "Load",
                (4.047, y - 0.35 + j * 0.05, 1.26 + h / 2),
                (0.01, 0.023, h),
                ice,
            )
        for j in range(5):
            cyl(
                "Key",
                (3.71, y - 0.22 + j * 0.111, 1.097),
                0.038,
                0.052,
                alert if j == 0 else orange,
            )
    pin("panel", (3.72, -0.26, 1.12), None)
    if scene.cycles.max_bounces > 1:
        for i in range(-10, 6, 3):
            light("Ceiling", "AREA", (i, -1, 3.62), "b6e4ff", 148, 2, (i, 0, 0))
