"""Axial commercial fan study, built as concentric serviceable stages."""

from math import cos, sin

from kit import (
    across,
    amber,
    box,
    clone,
    copper,
    cyan,
    cyl,
    dark,
    key,
    lathe,
    mat,
    mesh,
    navy,
    pivot,
    ring,
    silver,
    steel,
    tau,
)


def cascade(parent, r0, r1, width, count, color, sweep, twist):
    vertices = []
    for j in range(12):
        u = j / 11
        radius = r0 + u * (r1 - r0)
        chord = width * (0.48 + 0.52 * u)
        for i in range(16):
            t = tau * i / 16
            a = chord * 0.5 * cos(t)
            b = chord * (0.066 * sin(t) - 0.13 * cos(t) ** 2)
            theta = twist * (1.2 - 0.79 * u)
            vertices.append(
                (
                    a * sin(theta) + b * cos(theta) - 0.07 * u * u,
                    a * cos(theta) - b * sin(theta) + sweep * u * u,
                    radius,
                )
            )
    faces = []
    for j in range(11):
        for i in range(16):
            k = j * 16 + i
            l = j * 16 + (i + 1) % 16
            faces.append((k, l, l + 16, k + 16))
    faces.append(tuple(range(176, 192)))
    blade = mesh("Twisted aerofoil", vertices, faces, color, parent=parent, smooth=True)
    for j in range(1, count):
        clone(blade, (0, 0, 0), parent, (tau * j / count, 0, 0))


def build(root, track, fps, length):
    case = pivot("Intake casing", parent=root)
    rotor = pivot("Low pressure rotor", parent=root)
    stator = pivot("Guide vanes", parent=root)
    compressor = pivot("Compressor stage", parent=root)
    core = pivot("Rear bearing", parent=root)
    lathe(
        "Forged lip",
        [
            (-0.4, 1.19),
            (-0.33, 1.26),
            (-0.22, 1.28),
            (0.09, 1.27),
            (0.1, 1.14),
            (-0.31, 1.14),
        ],
        silver,
        case,
    )
    ring("Ceramic jacket", -0.04, 1.294, 0.34, 0.06, navy, case)
    for x in [-0.21, 0.085]:
        ring("Datum band", x, 1.303, 0.022, 0.04, copper, case)
    ring("Light guide", -0.398, 1.195, 0.011, 0.018, cyan, case)
    ring("Track", -0.25, 1.158, 0.13, 0.035, dark, case)
    for i in range(36):
        a = i * tau / 36
        cyl(
            "Hex fastener",
            (-0.389, 1.221 * cos(a), 1.221 * sin(a)),
            0.021,
            0.042,
            dark,
            case,
            across,
            6,
        )
        box(
            "Vernier",
            (-0.08, 1.295 * cos(a), 1.295 * sin(a)),
            (0.12 if i % 3 == 0 else 0.057, 0.008, 0.015),
            silver,
            case,
            rot=(a, 0, 0),
        )
    cascade(rotor, 0.257, 1.122, 0.396, 20, silver, 0.28, 0.93)
    lathe(
        "Spinner",
        [
            (-0.68, 0.002),
            (-0.65, 0.076),
            (-0.56, 0.153),
            (-0.39, 0.237),
            (-0.23, 0.286),
            (0.15, 0.299),
            (0.16, 0.02),
        ],
        navy,
        rotor,
    )
    ring("Rotor copper cuff", -0.205, 0.303, 0.055, 0.046, copper, rotor)
    ring("Cap", -0.544, 0.171, 0.026, 0.04, silver, rotor)
    for j in range(10):
        a = tau * j / 10
        cyl(
            "Pin",
            (-0.307, 0.263 * cos(a), 0.263 * sin(a)),
            0.015,
            0.032,
            silver,
            rotor,
            across,
            6,
        )
    ring("Primary shaft", 0.52, 0.113, 2.02, 0.04, steel, root)
    ring("Stator ring", 0, 1.142, 0.143, 0.067, steel, stator)
    ring("Vane shield", 0.015, 1.16, 0.045, 0.029, copper, stator)
    cascade(stator, 0.29, 1.08, 0.192, 29, mat("658796", 0.8, 0.28), -0.23, -0.69)
    ring("Stator hub", 0, 0.346, 0.236, 0.21, dark, stator)
    for k in range(3):
        pad = pivot("Impeller " + str(k), (k * 0.19, 0, 0), compressor)
        r = 0.88 - 0.095 * k
        ring("Bladed disk", 0, 0.42, 0.165, 0.29, steel, pad)
        cascade(pad, 0.404, r, 0.14, 32, copper if k == 0 else silver, 0.09, 0.82)
        ring("Knife edge", 0, r, 0.094, 0.022, navy, pad)
    lathe(
        "Nozzle",
        [
            (-0.12, 0.84),
            (-0.06, 0.97),
            (0.1, 0.97),
            (0.47, 0.81),
            (0.67, 0.64),
            (0.67, 0.58),
            (0.31, 0.64),
            (-0.11, 0.76),
        ],
        navy,
        core,
    )
    for x, r in [(-0.07, 0.98), (0.11, 0.975), (0.625, 0.692)]:
        ring("Flange", x, r, 0.046, 0.08, silver, core)
    ring("Thermal band", 0.51, 0.791, 0.04, 0.08, copper, core)
    ring("Exit line", 0.55, 0.76, 0.018, 0.06, amber, core)
    for f in range(length):
        t = f / fps
        spread = track("explode", t, (0, 0, 0))[0]
        spin = track("spin", t, (t * 2, 0, 0))[0]
        for part, base, delta in [
            (case, 0, -1.58),
            (rotor, 0, -0.73),
            (stator, 0.26, -0.14),
            (compressor, 0.55, 0.39),
            (core, 1.12, 1.25),
        ]:
            part.location.x = base + delta * spread
            key(part, f, "location")
        rotor.rotation_euler.x = spin
        compressor.rotation_euler.x = -spin * 1.2
        key(rotor, f, "rotation_euler")
        key(compressor, f, "rotation_euler")
    return (0, 0, 0), 6.4
