"""M-07 fictional demonstrator. Dimensions in metres. No flight dynamics solver."""

import math
from math import cos, pi, sin

from kit import (
    amber,
    ball,
    beam,
    box,
    cyl,
    dark,
    key,
    lathe,
    line,
    loft,
    mat,
    mesh,
    navy,
    pivot,
    ring,
    rubber,
    silver,
    smooth,
    steel,
    tau,
    teal,
)
from turbine import cascade


def foil(r, name, sections, side, paint):
    vs = []
    faces = []
    n = 24
    for y, x, z, chord, thick in sections:
        for j in range(n):
            a = j * tau / n
            f = (1 + cos(a)) * 0.5
            vs.append(
                (
                    x + (f - 0.5) * chord,
                    side * y,
                    z + thick * (sin(a) * (0.28 + f * 0.78) + 0.08),
                )
            )
    for k in range(len(sections) - 1):
        for j in range(n):
            a = k * n + j
            b = k * n + (j + 1) % n
            faces.append((a, a + n, b + n, b) if side > 0 else (a, b, b + n, a + n))
    faces.append(tuple(range(len(vs) - n, len(vs))))
    o = mesh(name, vs, faces, paint, parent=r, smooth=True)
    o.data.materials.append(silver)
    for i, poly in enumerate(o.data.polygons):
        if i % n in (0, 23):
            poly.material_index = 1


def bogie(root, x, y):
    mount = pivot("Gear hinge", (x, y, -1.16), root)
    cyl("Oleo", (0, 0, -0.97), 0.114, 1.85, silver, mount)
    cyl("Shock", (0, 0, -0.53), 0.157, 0.9, steel, mount)
    beam("Drag brace", (0, 0, -1.5), (-0.88, 0, -0.06), 0.069, steel, mount)
    hub = pivot("Wheel axle", (0, 0, -1.84), mount)
    axle = pivot("Tyres", parent=hub)
    for side in [1, -1]:
        cyl(
            "Radial",
            (0, side * 0.23, 0),
            0.5,
            0.29,
            rubber,
            axle,
            (pi / 2, 0, 0),
            32,
            0.062,
        )
        cyl("Brake", (0, side * 0.382, 0), 0.263, 0.022, steel, axle, (pi / 2, 0, 0))
        for j in range(8):
            a = j * tau / 8
            cyl(
                "Bore",
                (0.171 * sin(a), side * 0.401, 0.171 * cos(a)),
                0.042,
                0.017,
                dark,
                axle,
                (pi / 2, 0, 0),
                10,
            )
    return mount, axle


def build(root, sample, fps, length, obj, cfg):
    white = mat(obj["color"], 0.19, 0.25)
    if cfg.get("film"):
        white.node_tree.nodes.get("Principled BSDF").inputs[
            "Coat Weight"
        ].default_value = 0.38
        for x in (-7.94, -5.84, -3.37, 2.59, 4.72, 7.26, 8.86):
            ring(
                "Fuselage butt joint",
                x,
                1.943,
                0.016,
                0.005,
                mat("9eabb1", 0.21, 0.38),
                root,
            )
        for x in (-5.1, 6.72):
            box("Aerial base", (x, 0, 1.956), (0.56, 0.26, 0.076), white, root, 0.034)
            box(
                "Aerial fin",
                (x, 0, 2.08),
                (0.18, 0.04, 0.26),
                white,
                root,
                0.015,
                rot=(0, -0.39, 0),
            )
    orange = mat("ff7121", 0.22, 0.35)
    stations = [
        (-18.7, 0.13, 1.04),
        (-18, 0.38, 0.99),
        (-16, 0.86, 0.73),
        (-13, 1.42, 0.37),
        (-10, 1.79, 0.09),
        (-8, 1.91, 0),
        (-6, 1.94, 0),
        (9, 1.94, 0),
        (12, 1.93, 0),
        (14, 1.83, -0.04),
        (15, 1.68, -0.17),
        (15.9, 1.45, -0.35),
        (16.7, 1.04, -0.52),
        (17.24, 0.56, -0.58),
        (17.4, 0.24, -0.58),
        (17.46, 0.05, -0.58),
    ]
    loft(
        "Pressure hull", [(x, a, a, 0, z) for x, a, z in stations], white, root, 48, "X"
    )
    for s in (1, -1):

        def band(name, phi0, phi1, m, s=s):
            v = []
            for x, a, z in stations:
                for j in range(5):
                    phi = phi0 + j * (phi1 - phi0) / 4
                    v.append(
                        (x, s * (a + 0.016) * cos(phi), z + (a + 0.016) * sin(phi))
                    )
            mesh(
                name,
                v,
                [(i, i + 1, i + 6, i + 5) for i in range(len(v) - 5) if i % 5 != 4],
                m,
                parent=root,
                smooth=True,
            )

        band("Keel livery", -0.51, -1.58, navy)
        band("Pinstripe", -0.473, -0.42, orange)
        band("Window sweep", 0.142, 0.309, teal)
        if cfg["lod"] != "proxy":
            for j in range(39):
                x = -9.03 + j * 0.551
                if abs(x - 0.8) < 0.61:
                    continue
                y = 1.897 - max(0, -8 - x) * 0.043
                ball(
                    "Cabin reveal",
                    (x, s * y, 0.431),
                    (0.175, 0.041, 0.226),
                    silver,
                    root,
                    n=14,
                )
                ball(
                    "Porthole",
                    (x, s * (y + 0.021), 0.43),
                    (0.151, 0.043, 0.195),
                    dark,
                    root,
                    n=14,
                )
            for x in (-7.52, 0.8, 11.37):
                coords = []
                for j in range(32):
                    a = tau * j / 32
                    z = 0.12 + 0.89 * math.copysign(abs(sin(a)) ** 0.29, sin(a))
                    coords.append(
                        (
                            x + 0.46 * math.copysign(abs(cos(a)) ** 0.29, cos(a)),
                            s * ((1.95**2 - z * z) ** 0.5),
                            z,
                        )
                    )
                line("Door seal", coords, 0.018, steel, root, True)
                box("Latch", (x, s * 1.966, -0.05), (0.23, 0.018, 0.044), dark, root)
        # Wrap individual windscreen panes around the lofted nose.
        for i in range(3):
            v = []
            for k in range(8):
                u = (i + 0.025 + 0.95 * k / 7) / 3
                for high in [False, True]:
                    x = 16.51 - 2.37 * u * u - (0.59 if high else 0)
                    j = next(j for j, p in enumerate(stations) if p[0] >= x)
                    x0, r0, h0 = stations[j - 1]
                    x1, r1, h1 = stations[j]
                    f = (x - x0) / (x1 - x0)
                    rad = r0 + (r1 - r0) * f + 0.028
                    angle = 1.298 * u + 0.01 - (0.17 * u if high else 0)
                    v.append(
                        (x, s * rad * sin(angle), h0 + (h1 - h0) * f + rad * cos(angle))
                    )
            mesh(
                "Flight deck glazing",
                v,
                [(j, j + 1, j + 3, j + 2) for j in range(0, 14, 2)],
                dark,
                parent=root,
            )
        foil(
            root,
            "Main plane",
            [
                (1, 0, -0.86, 8, 0.58),
                (4, -0.91, -0.65, 6, 0.37),
                (10, -3.51, -0.26, 3.5, 0.25),
                (16, -6.17, 0.54, 1.6, 0.12),
                (17, -6.64, 0.98, 1.22, 0.075),
            ],
            s,
            white,
        )
        foil(
            root,
            "Sharklet",
            [
                (16.9, -6.64, 0.95, 1.3, 0.1),
                (17.36, -6.99, 1.57, 0.94, 0.08),
                (17.76, -7.63, 2.82, 0.42, 0.045),
            ],
            s,
            teal,
        )
        ball(
            "Position lamp",
            (-6.26, 17 * s, 1.05),
            (0.16, 0.1, 0.101),
            mat("ff3120" if s == 1 else "19ffa3", glow=6),
            root,
        )
        foil(
            root,
            "Tail plane",
            [(0.45, -14.37, 0.68, 4.12, 0.24), (6.2, -17.35, 1.47, 1.19, 0.086)],
            s,
            white,
        )
        for j in [3, 6.1, 9.4, 12]:
            ball(
                "Flap fairing",
                (-3.56 - j * 0.181, s * j, -1.28 + 0.097 * j),
                (0.96, 0.171, 0.182),
                steel,
                root,
            )
        y = s * 5.67
        beam("Pylon", (-0.8, y, -0.52), (1.57, y, -1.61), 0.344, steel, root)
        nac = pivot("Fan nacelle", (1.62, y, -1.88), root)
        lathe(
            "Intake shell",
            [
                (-1.94, 0.86),
                (-1.39, 1.02),
                (0.45, 1.14),
                (1.33, 1.096),
                (1.46, 1.047),
                (1.46, 0.935),
                (0.57, 0.9),
                (-1.78, 0.74),
            ],
            teal,
            nac,
        )
        ring("Polished lip", 1.4, 1.097, 0.175, 0.132, silver, nac)
        ring("Inspection line", -0.91, 1.08, 0.067, 0.042, orange, nac)
        lathe(
            "Exhaust nozzle",
            [(-2.59, 0.56), (-1.87, 0.89), (-1.72, 0.9), (-1.83, 0.72), (-2.59, 0.48)],
            steel,
            nac,
        )
        ring("Exhaust shadow", -2.37, 0.53, 0.05, 0.52, dark, nac)
        ring("Fan shadow", 0.75, 0.97, 0.045, 0.95, dark, nac)
        fan = pivot("Inlet fan", (0.97, 0, 0), nac)
        cascade(fan, 0.202, 0.92, 0.231, 19, steel, 0.17, -0.92)
        ball("Inlet cone", (0.06, 0, 0), (0.32, 0.26, 0.26), navy, fan)
        for f in range(length):
            fan.rotation_euler.x = sample(
                "spin", f / fps, ((f / fps + cfg.get("world_start", 0)) * 8.88, 0, 0)
            )[0]
            key(fan, f, "rotation_euler")
    loft(
        "Dorsal fin",
        [
            (0.8, 3.94, 0.24, -13.53, 0),
            (2.25, 2.73, 0.192, -14.4, 0),
            (6.95, 1.19, 0.095, -17.02, 0),
            (7.33, 1, 0.054, -17.25, 0),
        ],
        teal,
        root,
    )
    for s in (-1, 1):
        mesh(
            "Fin chevron",
            [
                (-17.81, s * 0.17, 5.94),
                (-14.88, s * 0.17, 5.1),
                (-14.48, s * 0.17, 4.38),
                (-17.76, s * 0.17, 5.32),
            ],
            [(0, 1, 2, 3)],
            orange,
            parent=root,
        )
    ball("Beacon", (-0.3, 0, 1.986), (0.122, 0.13, 0.098), amber, root)
    gears = [bogie(root, x, y) for x, y in [(11.32, 0), (-2.49, 2.68), (-2.49, -2.68)]]
    angle = obj.get("travel_m", 0) / (0.5 * obj["scale"])
    last = None
    for f in range(length):
        t = f / fps
        pos = sample("location", t, obj["position"])
        g = sample("gear", t)[0]
        if last is not None and g < 0.05 and pos[2] <= 3.54 * obj["scale"]:
            angle += math.hypot(pos[0] - last[0], pos[1] - last[1]) / (
                0.5 * obj["scale"]
            )
        last = pos
        for mount, wheels in gears:
            mount.rotation_euler.y = g * 1.52
            mount.scale = (max(0.002, 1 - smooth((g - 0.72) / 0.28)),) * 3
            key(mount, f, "scale")
            wheels.rotation_euler.y = sample("power", t, (angle, 0, 0))[0]
            key(mount, f, "rotation_euler")
            key(wheels, f, "rotation_euler")
    return (0, 0, 0.25), 68
