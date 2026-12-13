"""Cutaway service elevator. Cabin-space camera, moving shaft, sliding door."""

from math import pi, sin

from kit import (
    beam,
    box,
    cyl,
    dark,
    glass,
    inscription,
    ivory,
    key,
    light,
    mat,
    navy,
    pivot,
    rgb,
    rubber,
    sat,
    silver,
    steel,
    teal,
)
from northwell import front, ice, lit, orange, pin, saffron, slate


def cabin(evaluate, fps, length, power):
    blue = mat("224559", 0.24, 0.54)
    nickel = mat("86a1aa", 0.67, 0.35)
    plate = mat("314351", 0.18, 0.58, 5)
    sign = mat("101b28", 0.23, 0.32)
    stripe = mat("eb9132", 0.16, 0.44)
    lamps = mat("b7f6ff", glow=2.8)
    status = lamps.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"]
    # Fourth wall removed to photograph the cabin and its landing in one take.
    box("Lift deck", (-0.42, 0, -0.087), (2.6, 3.4, 0.174), plate, r=0.02)
    box("Ceiling", (-0.42, 0, 2.56), (2.68, 3.4, 0.19), navy)
    for n in range(12):
        box("Tread", (-1.62 + n * 0.206, 0, 0.001), (0.009, 3.38, 0.002), rubber)
    for i in range(2):
        z = 0.56 if i == 0 else 2.29
        height = 1.12 if i == 0 else 0.42
        box("Lining", (-0.45, 1.36, z), (2.65, 0.12, height), blue)
        for j in range(5):
            x = -1.5 + j * 0.52
            box(
                "Pressed sheet",
                (x, 1.28, z),
                (0.50, 0.052, height - 0.05),
                slate,
                r=0.014,
            )
            for k in (-0.205, 0.205):
                cyl(
                    "Rivet",
                    (x + k, 1.245, z + height * 0.32),
                    0.014,
                    0.015,
                    nickel,
                    rot=front,
                    n=8,
                )
    for z in (1.1, 2.08):
        box("Window trim", (-0.43, 1.286, z), (2.69, 0.168, 0.074), dark, r=0.01)
    for i in range(9):
        box("Window guards", (-1.67 + i * 0.31, 1.34, 1.6), (0.021, 0.05, 1), steel)
    for x in (-1.71, 0.735):
        box("Pillar", (x, 1.28, 1.26), (0.135, 0.21, 2.52), navy, r=0.02)
        box("Edge stripe", (x, 1.15, 1.27), (0.046, 0.026, 2.45), stripe)
    box("Back wall", (-1.74, 0.12, 1.27), (0.11, 2.56, 2.54), blue)
    for j in range(15):
        box("Vent", (-1.68, 0.37, 1.19 + j * 0.044), (0.034, 0.9, 0.016), rubber)
    for x in (-1.46, -0.31, 0.51):
        beam("Bracket", (x, 1.13, 0.87), (x, 1.32, 0.87), 0.031, nickel)
    beam("Rail", (-1.69, 1.13, 0.87), (0.66, 1.13, 0.87), 0.039, silver)
    box("Rail paint", (-0.47, 1.239, 0.58), (2.52, 0.038, 0.12), stripe)
    for k in range(23):
        box(
            "Chevrons",
            (-1.64 + k * 0.105, 1.213, 0.58),
            (0.052, 0.012, 0.136),
            dark,
            rot=(0, -0.44, 0),
        )
    box("Nameplate", (-0.49, 1.23, 2.307), (2.17, 0.068, 0.289), sign, r=0.018)
    inscription(
        "Car ID",
        "N O R T H W E L L      /      0 4",
        (-0.49, 1.19, 2.31),
        front,
        0.135,
        ivory,
    )
    # Recessed well with moving beams and passing lights visible beyond the grille.
    well = pivot("Shaft motion")
    box("Well", (-0.5, 2.02, 0), (4, 0.1, 24), mat("0e1b2a"), well)
    for x in (-1.32, 0.24):
        for j in range(3):
            beam(
                "Cable",
                (x + j * 0.051, 1.66, -10),
                (x + j * 0.051, 1.66, 10),
                0.019,
                steel,
            )
    for j in range(-7, 4):
        z = 1.42 * j
        box("I beam", (-0.49, 1.83, z), (3.45, 0.084, 0.088), nickel, well)
        box("Shaft lighting", (-0.48, 1.79, z + 0.11), (2.87, 0.04, 0.044), ice, well)
        for x in (-1.25, 0.24):
            beam(
                "Diagonal",
                (x - 0.68, 1.90, z),
                (x + 0.67, 1.90, z + 1.4),
                0.051,
                slate,
                well,
            )
    # Cabin door and a narrow call station at the leading edge of the opening.
    door = pivot("Lift door", (0.8, 0, 0))
    for j in range(4):
        y = -0.074 + j * 0.415
        box("Sliding leaf", (0, y, 1.22), (0.088, 0.412, 2.44), nickel, door, 0.014)
        box("Recess", (-0.048, y, 1.25), (0.016, 0.36, 2.17), plate, door, 0.006)
        box("Stripe", (-0.061, y, 0.6), (0.012, 0.41, 0.118), stripe, door)
        box("Window", (-0.064, y, 1.61), (0.014, 0.27, 0.68), glass, door, 0.005)
        for n in range(4):
            box(
                "Reflection",
                (-0.075, y, 1.35 + n * 0.166),
                (0.006, 0.255, 0.013),
                steel,
                door,
            )
    box("Door seal", (-0.02, -0.294, 1.21), (0.108, 0.035, 2.42), rubber, door)
    box("Sliding track", (0.79, 0.53, 2.39), (0.24, 1.85, 0.18), dark)
    box("Intercom jamb", (0.79, -0.428, 1.24), (0.18, 0.353, 2.48), orange, r=0.023)
    box("Intercom", (0.689, -0.411, 1.411), (0.063, 0.309, 0.839), navy, r=0.016)
    normal = (0, pi / 2, 0)
    side = (pi / 2, 0, -pi / 2)
    for j in range(7):
        box("Speaker", (0.651, -0.414, 1.455 + j * 0.031), (0.01, 0.196, 0.011), rubber)
    box("Signal", (0.648, -0.413, 1.735), (0.02, 0.236, 0.052), lamps, r=0.008)
    inscription("Help", "CALL", (0.645, -0.397, 1.392), side, 0.07, ivory)
    for x, r, m in [(0.646, 0.107, steel), (0.636, 0.088, rubber), (0.623, 0.072, lit)]:
        cyl("Call switch", (x, -0.368, 1.243), r, 0.018, m, rot=normal, n=40)
    pin("call_button", (0.61, -0.368, 1.243), None)
    pin("status", (0.66, -0.406, 1.745), None)
    for z in (0.11, 2.28):
        box("Indicator", (0.767, -0.616, z), (0.146, 0.02, 0.12), lamps, r=0.006)
    for x in (-1.13, 0.12):
        box("Fixture", (x, 0.18, 2.44), (0.16, 2, 0.087), dark)
        box("Lift strip", (x, 0.18, 2.385), (0.11, 1.94, 0.032), lamps)
    for x in (-1.37, -0.78, 0.16, 0.5):
        box("Lamp", (x, 1.228, 1.026), (0.25, 0.04, 0.03), lamps)
    # Landing, with an open near side to follow the worker into the corridor.
    box("Landing", (5.91, 0, -0.11), (10, 4.4, 0.22), plate)
    box("Threshold", (0.887, 0, 0.006), (0.118, 2.82, 0.014), saffron)
    box("Landing wall", (5.72, 1.92, 1.5), (9.9, 0.34, 3), teal)
    for j in range(7):
        x = 1.52 + j * 1.38
        box("Wall panel", (x, 1.697, 1.45), (1.33, 0.08, 2.79), blue, r=0.014)
        box("Edge", (x - 0.66, 1.592, 1.35), (0.095, 0.14, 2.7), steel)
        box("Wall wash", (x, 1.64, 2.21), (1.06, 0.06, 0.069), ice)
        box("Rail", (x, 1.63, 0.83), (1.37, 0.08, 0.18), saffron)
        box("Floor seam", (x, 0, 0.002), (0.013, 4, 0.004), dark)
        for k in range(5):
            box(
                "Drain",
                (x - 0.52 + k * 0.12, -0.97, 0.009),
                (0.055, 0.51, 0.018),
                rubber,
                rot=(0, 0, -0.39),
            )
    box("Exit sign", (3, 1.56, 1.81), (2.47, 0.106, 0.46), navy, r=0.02)
    inscription("Landing ID", "UPPER DECK    >", (3, 1.492, 1.812), front, 0.202, ice)
    # The shaft wall passes between the open side of the set and the landing.
    # Only the landing at travel=0 is visible through the opening.
    box("Shaft face", (5.87, -0.46, -5.03), (10, 0.094, 10), sign, well)
    for j in range(8):
        z = -1.28 * j - 0.12
        box("Shaft brace", (5.87, -0.525, z), (10, 0.08, 0.12), blue, well)
        box("Shaft lip", (5.87, -0.575, z + 0.046), (10, 0.023, 0.027), nickel, well)
    sun = light("Open side", "SUN", (1, -4, 3), "e2f1ff", 2.6 * power, 0.32)
    for frame in range(length):
        t = frame / fps

        def value(channel, t=t):
            return evaluate("set", channel, t, (0, 0, 0))[0]

        well.location.z = value("travel")
        door.location.y = sat(value("door")) * 1.73
        key(well, frame, "location")
        key(door, frame, "location")
        alarm = sat(value("alarm"))
        pulse = alarm * (0.77 + 0.23 * sin(6 * t))
        status.default_value = rgb("ff3110" if alarm > 0.3 else "bbffff")
        key(status, frame, "default_value")
        sun.data.color = (1, 0.91 - 0.73 * pulse, 0.94 - 0.88 * pulse)
        key(sun.data, frame, "color")
