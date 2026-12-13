"""Office suite and adjacent modular sets. The near wall is a removable movie flat."""

import random
from math import cos, pi, sin

import bpy
from kit import (
    amber,
    ball,
    beam,
    box,
    copper,
    cyan,
    cyl,
    dark,
    glass,
    inscription,
    ivory,
    key,
    light,
    line,
    mat,
    mesh,
    navy,
    pivot,
    rubber,
    steel,
    tau,
    teal,
)

wood = mat("995b36", 0, 0.46, -1)
oak = mat("c99968", 0, 0.53, -1)
wall = mat("7b918f", 0, 0.81, 4)
concrete = mat("aaa395", 0, 0.82, 9)
tile = mat("525d60", 0.14, 0.41, 9)
fabric = mat("173340", 0, 0.89, 63)
lamp = mat("ffcf8e", glow=3.4)
lightpanel = mat("b3e5ff", glow=1.65)
apricot = mat("f79452", glow=1.1)


def chair(x=0, y=0):
    stand = pivot("Task chair", (x, y, 0))
    for j in range(5):
        a = j * tau / 5
        beam(
            "Cast arm",
            (0, 0, 0.158),
            (0.302 * cos(a), 0.302 * sin(a), 0.088),
            0.027,
            steel,
            stand,
        )
        cyl(
            "Twin caster",
            (0.302 * cos(a), 0.302 * sin(a), 0.054),
            0.054,
            0.059,
            rubber,
            stand,
            (pi / 2, 0, a),
        )
    cyl("Lift", (0, 0, 0.26), 0.044, 0.312, dark, stand)
    box("Seat pan", (0, 0, 0.374), (0.399, 0.45, 0.078), dark, stand, 0.034)
    box("Seat cushion", (0, 0, 0.426), (0.472, 0.496, 0.094), fabric, stand, 0.044)
    for side in (-1, 1):
        beam(
            "Back stay",
            (-0.16, 0.18 * side, 0.372),
            (-0.263, 0.18 * side, 0.734),
            0.018,
            steel,
            stand,
        )
    box(
        "Lumbar back",
        (-0.268, 0, 0.737),
        (0.088, 0.455, 0.529),
        fabric,
        stand,
        0.044,
        (0, -0.133, 0),
    )
    for z in [0.6, 0.68, 0.76, 0.84, 0.92]:
        box(
            "Seam",
            (-0.219 - (z - 0.73) * 0.133, 0, z),
            (0.012, 0.412, 0.006),
            navy,
            stand,
            0.003,
        )


def books(x, y, height, length):
    for z in range(height):
        h = 0.38 * z + 0.15
        box("Shelf", (x, y, h), (length, 0.365, 0.044), wood)
        u = -length / 2 + 0.05
        for i in range(int(length * 12)):
            size = random.uniform(0.035, 0.087)
            u += size / 2
            w = random.uniform(0.209, 0.327)
            c = random.choice([navy, steel, ivory, teal, wood, copper])
            box("Binder", (x + u, y - 0.05, h + w * 0.5 + 0.023), (size, 0.218, w), c)
            if i % 3 == 0:
                box(
                    "Label",
                    (x + u, y - 0.161, h + 0.128),
                    (size * 0.72, 0.004, 0.061),
                    ivory,
                )
            u += size / 2 + 0.006
    for side in (-1, 1):
        box(
            "Bookend",
            (x + side * length * 0.5, y, 0.38 * height * 0.5),
            (0.046, 0.37, 0.38 * height),
            wood,
        )
    box("Library top", (x, y, 0.38 * height), (length, 0.38, 0.046), oak)


def plant(x, y):
    cyl("Planter", (x, y, 0.187), 0.197, 0.367, ivory, n=24, edge=0.023)
    cyl("Soil", (x, y, 0.379), 0.168, 0.018, mat("372518", grain=13))
    for j in range(14):
        a = tau * j / 14
        w = random.uniform(0.15, 0.43)
        h = random.uniform(0.496, 0.878)
        tip = (x + w * cos(a), y + w * sin(a), h + 0.39)
        beam("Stalk", (x, y, 0.344), tip, 0.006, teal, n=6)
        ball(
            "Leaf",
            tip,
            (0.061, 0.019, 0.165),
            random.choice(["2e6846", "39765c", "6d804f"]),
            rot=(0, 0.86, a),
            n=12,
        )


def station():
    chair()
    box("Writing surface", (1.134, 0, 0.738), (0.85, 1.884, 0.074), wood, r=0.022)
    box("Brass edge", (0.707, 0, 0.74), (0.008, 1.85, 0.012), copper)
    for y in (-0.858, 0.858):
        for x in (0.812, 1.45):
            box("Leg", (x, y, 0.35), (0.052, 0.05, 0.70), dark, r=0.01)
        box("Foot", (1.13, y, 0.03), (0.72, 0.059, 0.043), steel)
    box("Screen shell", (1.282, 0, 1.139), (0.044, 0.854, 0.487), rubber, r=0.018)
    box("Display", (1.258, 0, 1.14), (0.005, 0.817, 0.452), mat("073750", glow=0.72))
    for j in range(11):
        box(
            "Instrument ticks",
            (1.251, -0.334 + 0.066 * j, 0.984),
            (0.005, 0.002, 0.02),
            cyan,
        )
    for j in range(3):
        line(
            "Diagnostic",
            [
                (
                    1.249,
                    -0.357 + i * 0.022,
                    1.07 + j * 0.068 + sin(i * 0.32 + j) * 0.056 + sin(i * 1.8) * 0.012,
                )
                for i in range(33)
            ],
            0.0032,
            [cyan, amber, lightpanel][j],
        )
    cyl("Swivel", (1.309, 0, 0.895), 0.036, 0.23, steel)
    box("Stand", (1.294, 0, 0.797), (0.22, 0.34, 0.041), dark, r=0.009)
    box("Keyboard", (0.88, 0, 0.788), (0.163, 0.441, 0.024), navy, r=0.009)
    for i in range(5):
        box("Keys", (0.819 + i * 0.03, 0, 0.804), (0.023, 0.417, 0.01), steel)
    ball("Mouse", (0.889, -0.332, 0.798), (0.066, 0.04, 0.021), dark)
    for j in range(4):
        box(
            "Reports",
            (1.04, 0.62, 0.79 + 0.02 * j),
            (0.324, 0.237, 0.019),
            [navy, ivory, copper, ivory][j],
            rot=(0, 0, j * 0.14),
        )
    cyl("Mug", (0.99, -0.62, 0.85), 0.049, 0.154, teal, n=28, edge=0.008)
    cyl("Coffee", (0.99, -0.62, 0.928), 0.041, 0.002, leather())
    cyl("Lamp foot", (1.358, -0.737, 0.789), 0.126, 0.028, dark)
    beam("Lamp post", (1.358, -0.737, 0.797), (1.358, -0.737, 1.30), 0.014, copper)
    beam("Lamp arm", (1.358, -0.737, 1.30), (0.993, -0.737, 1.38), 0.014, copper)
    cyl("Shade", (0.993, -0.737, 1.34), 0.093, 0.12, teal, rot=(0, 0.3, 0))
    cyl("Bulb", (0.972, -0.737, 1.277), 0.086, 0.017, lamp, rot=(0, 0.3, 0))


def leather():
    return mat("312524")


def fitting(p, l=1.5):
    box("Luminaire", p, (l, 0.2, 0.08), dark)
    x, y, z = p
    box("Diffuser", (x, y, z - 0.047), (l - 0.06, 0.156, 0.028), lamp)


def shell(x0, x1, y, w):
    count = round(x1 - x0)
    box("Slab", ((x1 + x0) / 2, y, -0.113), (x1 - x0, w, 0.2), dark)
    for i in range(count):
        for j in range(round(w)):
            box(
                "Stone tile",
                (x0 + i + 0.5, y - w * 0.5 + j + 0.5, -0.02),
                (0.996, 0.996, 0.04),
                tile,
            )
    box("Ceiling", ((x1 + x0) / 2, y, 3.18), (x1 - x0, w, 0.17), wall)
    for i in range(0, count, 2):
        fitting((x0 + i + 1, y, 3.01))
    for i in range(count + 1):
        o = box(
            "Near window frame", (x0 + i, y - w / 2, 1.52), (0.136, 0.11, 3.04), dark
        )
        o.visible_camera = False
    for z in (0.5, 1.98, 2.37, 2.86):
        o = box(
            "Near window rail",
            ((x1 + x0) / 2, y - w / 2, z),
            (x1 - x0, 0.12, 0.061),
            dark,
        )
        o.visible_camera = False


def office(evaluate, fps, length, hinged=False):
    box("Extended floor", (-3, -4, -0.033), (21, 4, 0.061), tile)
    shell(-11, -3, -0.5, 4)
    shell(-3, 4, 0, 6)
    box("Corridor bulkhead", (-11, -0.5, 1.56), (0.22, 4, 3.16), wall)
    box("North wall", (-7, 1.51, 1.55), (8, 0.15, 3.12), wall)
    box("Wainscot", (-7, 1.4, 0.54), (8, 0.11, 1.08), teal)
    box("Rail", (-7, 1.3, 1.07), (8, 0.063, 0.06), oak)
    box("Baseboard", (-7, 1.298, 0.105), (8, 0.063, 0.16), navy)
    for i, x in enumerate([-9.24, -6.32, -3.85]):
        box("Frame", (x, 1.29, 1.124), (1.26, 0.162, 2.25), navy)
        box("Oak door", (x, 1.19, 1.084), (1.122, 0.079, 2.165), wood)
        box("Frosted glass", (x, 1.141, 1.511), (0.89, 0.02, 0.92), lightpanel)
        for j in range(8):
            box("Slat", (x, 1.12, 1.1 + j * 0.119), (0.894, 0.035, 0.023), steel)
        box("Door pull", (x + 0.36, 1.082, 0.976), (0.21, 0.063, 0.038), steel)
        inscription(
            "Door ID", "0" + str(5 + i), (x, 1.088, 1.519), (pi / 2, 0, 0), 0.224, navy
        )
        box("Wall light", (x - 0.831, 1.35, 2.01), (0.12, 0.18, 0.58), lamp)
    for x in [-10.42, -8.01, -5.26]:
        box("Pillar", (x, 1.4, 1.56), (0.184, 0.62, 3.118), concrete)
    for i in [0, 1]:
        y = [-2.208, 1.498][i]
        box("Meeting wall", (-3, y, 1.52), (0.148, [1.58, 3.00][i], 3.11), teal)
    box("Lintel", (-3, -0.71, 2.711), (0.26, 1.42, 0.81), navy)
    for y in [-1.409, 0.012]:
        box("Door jamb", (-3, y, 1.186), (0.218, 0.07, 2.372), steel)
    if hinged:
        from acting import hinge

        hinge(evaluate, fps, length, wood)
    else:
        panel = pivot("Sliding partition", (-3, -0.702, 0))
        box("Panel", (0, 0, 1.158), (0.061, 1.384, 2.316), wood, panel)
        box("Inset", (0.038, 0, 1.55), (0.011, 1.26, 0.946), glass, panel)
        box("Clearance lamp", (0.106, -0.054, 2.33), (0.031, 1.278, 0.031), cyan, panel)
        for f in range(length):
            panel.location.y = (
                -0.702 + 1.472 * evaluate("set", "door", f / fps, (1, 0, 0))[0]
            )
            key(panel, f, "location")
    box("Study back", (0.5, 3.031, 1.56), (7, 0.128, 3.12), concrete)
    box("Return wall", (4, 0, 1.56), (0.12, 6, 3.12), wall)
    books(-1.91, 2.74, 6, 1.76)
    for i in range(2):
        x = 0.02 + 1.63 * i
        box("Window reveal", (x, 2.916, 1.726), (1.64, 0.067, 2.23), dark)
        box("Daylight", (x, 2.871, 1.726), (1.534, 0.026, 2.121), lightpanel)
        for j in range(18):
            box(
                "Venetian blind",
                (x, 2.81, 0.743 + 0.117 * j),
                (1.54, 0.093, 0.067),
                wood,
                rot=(0.38, 0, 0),
            )
    for i in range(2):
        x = 2.88 + i * 0.678
        box("Cabinet", (x, 2.63, 0.74), (0.659, 0.57, 1.48), navy)
        for j in range(5):
            box("Drawer", (x, 2.337, 0.18 + j * 0.285), (0.58, 0.038, 0.25), wall)
            box("Pull", (x, 2.293, 0.18 + j * 0.285), (0.173, 0.057, 0.04), steel)
    plant(2.12, 1.97)
    plant(-1.22, 2.19)
    plant(-7.47, 0.92)
    station()


def build(s, evaluate, fps, length, power, warm):
    env = s["environment"]["preset"]
    indoors = env in ("office", "residential", "corridor")
    if indoors:
        office(
            evaluate,
            fps,
            length,
            any(a.get("contact") == "handle" for a in s["actions"]),
        )
        if s.get("film"):
            bpy.data.objects["Mouse"].location = (0.775, -0.323, 0.798)
        if env == "residential":
            box("Sofa", (-1.57, 1.1, 0.26), (1.72, 0.73, 0.5), fabric, r=0.081)
            box("Backrest", (-1.57, 1.43, 0.566), (1.74, 0.165, 0.58), teal, r=0.062)
    elif env == "hangar":
        box("Apron", (0, 0, -0.12), (190, 170, 0.24), tile)
        box("Roof", (0, 0, 20), (110, 115, 0.26), steel)
        box("Rear cladding", (0, 57, 10), (110, 0.3, 20), concrete)
        for x in range(-54, 55, 9):
            box("Portal", (x, 56, 10), (0.54, 0.64, 20), navy)
            for z in (16, 19):
                beam("Chord", (x, -55, z), (x, 56, z), 0.19, steel)
            for j in range(-9, 9):
                beam(
                    "Web",
                    (x, j * 6, 16 + (j % 2) * 3),
                    (x, (j + 1) * 6, 16 + ((j + 1) % 2) * 3),
                    0.139,
                    copper,
                )
            for y in range(-45, 52, 15):
                box("Skylight", (x, y, 15.88), (1.6, 8, 0.18), lightpanel)
            if x % 18 == 0:
                light("Bay", "AREA", (x, 0, 15), "def4ff", 2600 * power, 10, (x, 0, 0))
            for z in (4, 8, 12):
                box("Glazing", (x, 56.7, z), (8.33, 0.1, 2), lightpanel)
        for sign in [-1, 1]:
            for x in range(-50, 51, 5):
                box("Limit stripe", (x, sign * 22, 0.015), (3, 0.16, 0.021), apricot)
    elif env == "tunnel":
        box("Service road", (0, 0, -0.09), (202, 14, 0.18), tile)
        for i in range(21):
            x = i * 10 - 100
            arch = [
                (x, 5 * cos(j * pi / 20), 1 + 5 * sin(j * pi / 20)) for j in range(21)
            ]
            line("Segment rib", arch, 0.14, steel)
            if i < 20:
                mesh(
                    "Vault",
                    arch + [(x + 10, y, z) for _, y, z in arch],
                    [(j, j + 1, j + 22, j + 21) for j in range(20)],
                    concrete,
                )
            for sign in [-1, 1]:
                box("Curb", (x, sign * 5, 0.48), (10, 0.32, 1), concrete)
                box("Hazard strip", (x, sign * 4.81, 0.77), (8, 0.05, 0.089), amber)
            light("Work cone", "SPOT", (x, 0, 5.75), warm, 670 * power, 0.22, (x, 0, 0))
            box("Tube", (x, 0, 5.83), (1.66, 0.29, 0.12), lightpanel)
    else:
        shell(-12, 16, 0, 12)
        for x in range(-12, 17, 4):
            for sign in (-1, 1):
                box("Column", (x, sign * 5.6, 1.5), (0.3, 0.32, 3), steel)
                beam("Brace", (x, sign * 5.5, 2), (x, sign * 4.5, 3), 0.08, copper)
            for i in range(3):
                beam(
                    "Conduit",
                    (x - 4, 4.8, 2.01 + i * 0.32),
                    (x, 4.8, 2.01 + i * 0.32),
                    0.098,
                    teal if i else copper,
                )
            box("Tool chest", (x, 4, 0.55), (1.45, 0.54, 1.08), navy)
        box("Back wall", (2, 6.01, 1.5), (28, 0.15, 3), concrete)
    light("Sun through louvers", "SUN", (2.37, -5, 3.45), warm, power * 3.37, 0.042)
    if bpy.context.scene.cycles.max_bounces > 1:
        light("Practical", "POINT", (0.982, -0.74, 1.199), "ffbe6a", 27, 0.117)
        light("Window", "AREA", (0.4, 2.7, 1.96), "c4efff", 140 * power, 2, (0, 0, 1))
        light("Pool", "SPOT", (-4, -1, 2.92), "ffd799", 280, 0.31, (-5, -0.4, 0.11))
