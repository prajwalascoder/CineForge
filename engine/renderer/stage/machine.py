"""Section model of a fictional service lift and its paired winding drums."""

from math import cos, pi, sin

from kit import (
    ball,
    beam,
    box,
    cyan,
    cyl,
    dark,
    glass,
    inscription,
    ivory,
    key,
    mat,
    navy,
    pivot,
    rubber,
    silver,
    steel,
    tau,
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


def wheel(parent, p, r, num=8):
    hub = pivot("Sheave", p, parent)
    for z in (-0.17, 0.17):
        cyl("Cheek", (0, z, 0), r, 0.071, steel, hub, front, 56, 0.011)
        cyl("Spoke plate", (0, z * 1.3, 0), r * 0.81, 0.05, navy, hub, front)
        for i in range(num):
            a = tau * i / num
            box(
                "Web",
                (0.43 * r * cos(a), z * 1.51, 0.43 * r * sin(a)),
                (0.78 * r, 0.054, 0.096),
                orange,
                hub,
                rot=(0, -a, 0),
            )
    cyl("Spindle", (0, 0, 0), 0.18, 0.69, silver, hub, front)
    return hub


def section(root, sample, fps, length, solo=False):
    # The origin sits halfway up the shaft. Distances are fictional design units in metres.
    edge = mat("cf7951", 0.18, 0.37)
    for side in (-1, 1):
        x = side * 2.35
        box("Wall", (x, 0, 0), (0.62, 4, 22.9), slate, root)
        box("Section", (x, -2.015, 0), (0.619, 0.061, 22.89), edge, root)
        for j in range(72):
            box(
                "Hatching",
                (x, -2.064, -11.15 + j * 0.311),
                (0.61, 0.022, 0.028),
                navy,
                root,
                rot=(0, -0.52, 0),
            )
        box("Flange", (side * 1.87, 0.1, 0), (0.14, 0.37, 22.33), steel, root)
        box("Strip", (side * 1.981, -1.23, 0), (0.046, 0.083, 22.45), ice, root)
        for i in range(-10, 11, 2):
            box("Fixing", (side * 1.911, 0.12, i), (0.29, 0.82, 0.22), silver, root)
            box("Anchor", (side * 2.86, -1.1, i), (0.38, 0.58, 0.41), slate, root)
            cyl(
                "Fastener", (side * 2.83, -1.44, i), 0.086, 0.16, silver, root, front, 6
            )
        for i in range(-9, 10, 6):
            box("Landing", (side * 5, 0, i - 1.42), (4.71, 3.98, 0.33), concrete, root)
            box("Slice", (side * 5, -1.996, i - 1.42), (4.69, 0.06, 0.33), edge, root)
            for k in range(5):
                beam(
                    "Post",
                    (side * (3 + 0.87 * k), -1.62, i - 1.39),
                    (side * (3 + 0.87 * k), -1.62, i - 0.19),
                    0.035,
                    steel,
                    root,
                )
            for z in (-0.23, -0.81):
                beam(
                    "Rail",
                    (side * 2.76, -1.62, i + z),
                    (side * 7.26, -1.62, i + z),
                    0.052,
                    saffron,
                    root,
                )
    box("Back", (0, 2.1, 0), (5.18, 0.21, 23), dark, root)
    for i in range(-11, 12):
        box("Rib", (0, 1.92, i), (4.26, 0.14, 0.12), slate, root)
        box("Indicator", (1.58, 1.77, i), (0.21, 0.08, 0.066), lit, root)
    for side in (-1, 1):
        box("Guide", (side * 1.52, 1.75, 0), (0.117, 0.09, 21.95), steel, root)
    cabin = pivot("Cabin", parent=root)
    box("Shell", (0, 0, 0), (3.24, 2.71, 2.59), orange, cabin, 0.108)
    box("Window seal", (0, -1.36, 0.18), (2.93, 0.079, 1.52), rubber, cabin, 0.09)
    box("Interior", (0, -1.421, 0.19), (2.69, 0.048, 1.32), glass, cabin, 0.05)
    for x in (-0.47,) if solo else (-0.62, 0.62):
        ball("Passenger", (x, -1.49, 0.21), (0.18, 0.115, 0.244), dark, cabin)
        ball("Suit", (x, -1.5, -0.31), (0.375, 0.114, 0.31), teal, cabin)
        ball("Helmet", (x, -1.51, 0.36), (0.207, 0.146, 0.155), ivory, cabin)
        box("Visor", (x, -1.58, 0.312), (0.472, 0.17, 0.045), saffron, cabin)
    box("Seal", (0, -1.535, 0.17), (0.081, 0.16, 1.45), dark, cabin)
    inscription("Cabin code", "04", (0, -1.384, -0.888), front, 0.39, ivory, cabin)
    for sign in (-1, 1):
        box("Rub strip", (0, 0, sign * 1.286), (3.37, 2.89, 0.129), navy, cabin)
        box("Light", (sign * 1.31, -1.41, -0.911), (0.19, 0.084, 0.093), lit, cabin)
        beam("Sling", (sign * 1.49, 0, 1.31), (0, 0, 2.18), 0.068, steel, cabin)
    pin("car", (0, -1.63, 0.43), cabin)
    pin("depth", (0, -1.63, 0), cabin)
    pin("landing", (0, -1.63, 9), root)
    cable = cyl("Carry line", (0, 0, 0), 0.063, 1, silver, root)
    wheel_root = wheel(root, (0.9, 0, 11.76), 0.91)
    beam("Return line", (1.81, 0, 11.76), (1.81, 0, -10.8), 0.048, steel, root)
    covers = []
    for side in (-1, 1):
        door = pivot("Front slice", parent=root)
        box("Lift casing", (0, -2.41, 0), (2.65, 0.42, 22.92), ochre, door)
        box("Reveal", (0, -2.639, 0), (2.48, 0.055, 22.62), orange, door)
        for j in range(-10, 11, 2):
            box("Lit slit", (0, -2.683, j), (1.98, 0.061, 0.14), lit, door)
        covers.append((door, side))
    for f in range(length):
        t = f / fps
        z = sample("power", t, (-9, 0, 0))[0]
        cabin.location.z = z
        key(cabin, f, "location")
        cable.location.z = (z + 2.18 + 11.76) / 2
        cable.scale.z = 11.76 - z - 2.18
        key(cable, f, "location", "scale")
        wheel_root.rotation_euler.y = (z + 9) / 0.91
        key(wheel_root, f, "rotation_euler")
        u = sample("explode", t, (1, 0, 0))[0]
        for door, sign in covers:
            door.location.x = sign * (1.34 + 8 * u + 220 * max(0, u - 0.84))
            door.scale.x = max(0.00001, 1 - u * u)
            key(door, f, "location", "scale")
    return (0, 0, 0), 46


def hoist(root, sample, fps, length):
    # Two opposed drives around a common shaft. Separate collars move along the shaft axis.
    box("Skid", (0, 0, -1.66), (11, 3.64, 0.37), slate, root, 0.07)
    for x in (-4.2, -2.83, -1.3, 1.3, 2.83, 4.2):
        box("Support", (x, 0, -1.11), (0.34, 2.42, 0.84), navy, root, 0.066)
        for side in (-1, 1):
            cyl("Anchor", (x, side * 1.03, -0.659), 0.12, 0.14, silver, root, n=6)
    drum = pivot("Winding drum", parent=root)
    rot = (0, pi / 2, 0)

    def shaft(name, x, r, w, m, parent=drum):
        return cyl(name, (x, 0, 0), r, w, m, parent, rot, 64, edge=0.025)

    shaft("Axle", 0, 0.306, 10, steel)
    shaft("Drum", 0, 1.01, 2.18, navy)
    for j in range(4):
        a = j * pi / 2
        box(
            "Witness mark",
            (0, 1.069 * cos(a), 1.069 * sin(a)),
            (1.86, 0.015, 0.077),
            orange,
            drum,
            rot=(a, 0, 0),
        )
    for i in range(23):
        shaft("Wire", -0.94 + i * 0.085, 1.064, 0.079, steel)
    box("Cable well", (0, -1.041, -1.47), (0.83, 0.39, 0.122), rubber, root, 0.03)
    for i in range(3):
        beam(
            "Cable",
            (-0.18 + i * 0.18, -1.041, -1.49),
            (-0.18 + i * 0.18, -1.041, 0),
            0.038,
            steel,
            root,
        )
    drives = []
    for sign in (-1, 1):
        shaft("Lip", sign * 1.085, 1.27, 0.14, orange)
        shaft("Boss", sign * 1.195, 0.91, 0.11, steel)
        for j in range(8):
            a = tau * j / 8
            cyl(
                "Pin",
                (sign * 1.26, 0.72 * cos(a), 0.72 * sin(a)),
                0.067,
                0.14,
                dark,
                drum,
                rot,
                6,
            )
        x = sign * 3.86
        motor = pivot("Drive", (x, 0, 0), root)
        shaft("Motor barrel", 0, 1.011, 1.78, teal if sign == 1 else navy, motor)
        for i in range(22):
            a = tau * i / 22
            box(
                "Cooling vane",
                (0, 1.04 * cos(a), 1.04 * sin(a)),
                (1.48, 0.135, 0.045),
                steel,
                motor,
                rot=(a, 0, 0),
            )
        shaft("Bearing", sign * 0.921, 1.095, 0.19, navy, motor)
        shaft("Cover", sign * 1.04, 0.87, 0.12, steel, motor)
        shaft("Vent", sign * 1.151, 0.66, 0.17, dark, motor)
        for j in range(-3, 4):
            box(
                "Grille",
                (sign * 1.248, 0, j * 0.146),
                (0.042, 1.23 - j * j * 0.053, 0.052),
                steel,
                motor,
            )
        shaft("Flange", -sign * 0.937, 1.12, 0.14, steel, motor)
        shaft("Sleeve", -sign * 1.18, 0.678, 0.39, brass, motor)
        box("Plate", (0, -1.1, 0.07), (1.01, 0.066, 0.486), dark, motor)
        inscription(
            "Drive ID",
            "A" if sign < 0 else "B",
            (0, -1.151, 0.065),
            front,
            0.291,
            ivory,
            motor,
        )
        pin("primary" if sign < 0 else "backup", (0, -1.177, 0.39), motor)
        clutch = pivot("Coupling", parent=root)
        shaft("Hub", 0, 0.69, 0.65, steel, clutch)
        shaft("Gear", 0, 0.801, 0.326, saffron if sign > 0 else ochre, clutch)
        for j in range(24):
            a = tau * j / 24
            box(
                "Tooth",
                (0, 0.834 * cos(a), 0.834 * sin(a)),
                (0.3, 0.15, 0.117),
                saffron if sign > 0 else ochre,
                clutch,
                0.015,
                (a, 0, 0),
            )
        shaft("Band", sign * 0.293, 0.71, 0.084, cyan if sign > 0 else alert, clutch)
        pin("collar" if sign > 0 else "release", (0, 0, 0), clutch)
        drives.append((clutch, sign))
    pin("coil", (0, -1.11, 0.41), root)
    for f in range(length):
        t = f / fps
        drum.rotation_euler.x = sample("spin", t)[0]
        key(drum, f, "rotation_euler")
        for clutch, sign in drives:
            u = sample("gear", t)[0] if sign > 0 else sample("explode", t)[0]
            clutch.location.x = sign * (2.341 - 0.726 * u)
            clutch.rotation_euler.x = drum.rotation_euler.x if sign > 0 else 0
            key(clutch, f, "location", "rotation_euler")
    return (0, 0, 0), 17
