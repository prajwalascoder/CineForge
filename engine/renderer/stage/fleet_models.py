"""Original medium-distance airliners. Local +X through the nose, Z up."""

from math import cos, pi, radians, sin, tan, tau
import bpy
from aircraft import foil
from airport_site import Panels
from kit import (
    ball,
    beam,
    cyl,
    inscription,
    key,
    lathe,
    loft,
    mat,
    pivot,
    rubber,
    scene,
    silver,
    steel,
)
from narrowbody import airframe


def fin(root, s, scheme, code, paint):
    length = s["length"]
    height = s["height"]
    z = s["axis"] + s["width"] * 0.30

    # Fin sweeps from the dorsal fillet to a narrower swept tip.
    def at(u, v, side=0):
        lead = 0.727 + 0.166 * v
        aft = 0.965 + 0.009 * v
        return (
            -length * (lead + (aft - lead) * u),
            side * (0.17 - 0.106 * v),
            z + (height - z) * v,
        )

    b = Panels()
    inks = [mat(c, 0.12, 0.285) for c in scheme[2:6]]
    for side in (-1, 1):
        for j in range(16):

            def stripes(t):
                return (0, 0.21 + 0.27 * t, 0.40 + 0.27 * t, 0.58 + 0.26 * t, 1)

            for i in range(4):

                def vtx(k, n):
                    v = k / 16
                    return at(stripes(v)[n], v, side)

                b.face(
                    inks[i], vtx(j, i), vtx(j, i + 1), vtx(j + 1, i + 1), vtx(j + 1, i)
                )
        if code in ("AC", "UA", "QR"):
            b.face(
                inks[0],
                at(0, 0, side * 1.22),
                at(1, 0, side * 1.22),
                at(1, 1, side * 1.22),
                at(0, 1, side * 1.22),
            )
            if code == "AC":
                pts = [
                    at(
                        0.54 + 0.28 * cos(k * tau / 30),
                        0.61 + 0.174 * sin(k * tau / 30),
                        side * 1.4,
                    )
                    for k in range(30)
                ]
                b.face(inks[1], *pts)
            if code == "UA":
                for j in range(6):
                    v = 0.25 + 0.129 * j
                    b.face(
                        inks[1],
                        at(0.08, v, side * 1.4),
                        at(0.99, v + 0.09, side * 1.4),
                        at(0.99, v + 0.12, side * 1.4),
                        at(0.08, v + 0.03, side * 1.4),
                    )
            if code == "QR":
                b.face(
                    inks[1],
                    *[
                        at(u, v, side * 1.4)
                        for u, v in (
                            (0.05, 0.33),
                            (0.30, 0.49),
                            (0.26, 0.62),
                            (0.66, 0.56),
                            (0.97, 0.92),
                            (0.66, 0.44),
                            (0.49, 0.21),
                        )
                    ],
                )
    for u in (0, 1):
        b.face(paint, at(u, 0, -1), at(u, 1, -1), at(u, 1, 1), at(u, 0, 1))
    b.face(paint, at(0, 1, -1), at(1, 1, -1), at(1, 1, 1), at(0, 1, 1))
    b.finish("Painted vertical stabilizer", root)


def powerplant(root, p, r, coat, ink):
    mount = pivot("Nacelle", p, root)

    def skin(label, pts, m):
        lathe(label, [(x * r, y * r) for x, y in pts], m, mount, n=32)

    skin(
        "Fan cowl",
        [
            (-2.65, 0.64),
            (-1.45, 0.92),
            (-0.67, 1),
            (-0.16, 0.975),
            (-0.16, 0.86),
            (-2.65, 0.60),
        ],
        coat,
    )
    skin(
        "Intake rim",
        [(-0.17, 0.975), (-0.04, 0.96), (0, 0.905), (-0.035, 0.853), (-0.17, 0.85)],
        silver,
    )
    skin(
        "Intake shadow",
        [(-0.48, 0.85), (-0.17, 0.85), (-0.20, 0.82), (-0.55, 0.78)],
        ink,
    )
    skin(
        "Exhaust core", [(-3.26, 0.25), (-2.68, 0.54), (-1.87, 0.55), (-2, 0.2)], steel
    )
    cyl("Fan disc", (-0.49 * r, 0, 0), 0.83 * r, 0.045, ink, mount, (0, pi / 2, 0), 32)
    blades = Panels()
    for i in range(18):

        def pt(radius, k):
            u = tau * (i + k) / 18
            return (-0.42 * r, r * radius * cos(u), r * radius * sin(u))

        blades.face(steel, pt(0.16, 0), pt(0.81, 0.46), pt(0.81, 0.97), pt(0.16, 0.45))
    blades.finish("Fan blades", mount)
    ball("Spinner", (-0.38 * r, 0, 0), (0.3 * r, 0.2 * r, 0.2 * r), silver, mount, n=12)


def wheels(root, s):
    def bogie(x, y, count, r):
        beam("Oleo", (x, y, r), (x, y, s["axis"]), r * 0.25, silver, root)
        beam(
            "Brace", (x, y, 1.75 * r), (x + 1.2, y, s["axis"] - 0.4), 0.09, steel, root
        )
        for j in range(count):
            a = x + 2.36 * r * (j - (count - 1) / 2)
            cyl("Axle", (a, y, r), 0.145, r * 2.1, steel, root, (pi / 2, 0, 0), 12)
            for d in (-1, 1):
                q = (a, y + d * 0.72 * r, r)
                cyl("Tyre", q, r, 0.62 * r, rubber, root, (pi / 2, 0, 0), 20, 0.035)
                cyl(
                    "Brake hub", q, r * 0.51, 0.66 * r, silver, root, (pi / 2, 0, 0), 16
                )

    bogie(-s["noseGear"], 0, 1, 0.39 if s["width"] < 5 else 0.51)
    for side in (-1, 1):
        bogie(
            -s["mainGear"],
            side * s["width"] * (1.62 if s["wheels"] == 22 else 0.91),
            {6: 1, 10: 2, 14: 3, 22: 2}[s["wheels"]],
            0.61 if s["width"] > 5 else 0.46,
        )
        if s["wheels"] == 22:
            bogie(-s["mainGear"] - 3.7, side * 2.72, 3, 0.64)


def model(typ, s, code, palette):
    if typ == "737-8" and code == "FZ":
        root = airframe("737-8 • fleet", (0, 0, 0), "")
        root.rotation_euler.z = 0
        return root
    root = pivot(typ, (0, 0, 0))
    title, ink, *_ = palette
    paint = mat(ink, 0.14, 0.29)
    paint.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.31
    glass = mat("162634", 0.33, 0.19)
    skin = mat("c0c7cb", 0.38, 0.36)
    letter = mat(palette[2], 0.14, 0.35)
    cowl = mat(palette[-1], 0.17, 0.29)
    length = s["length"]
    half = s["span"] * 0.5
    r = s["width"] / 2
    double = s["decks"] == 2
    z = s["axis"]
    h = r * (1.19 if double else 1.033)
    nose = {
        "A380-800": 2.07,
        "A350-900": 2.84,
        "787-9": 2.91,
        "777-300ER": 2.72,
        "A320neo": 2.48,
    }[typ] * r
    profile = [
        (0, 0.02, -0.26),
        (0.057 * nose, 0.285, -0.23),
        (0.17 * nose, 0.52, -0.19),
        (0.32 * nose, 0.703, -0.15),
        (0.53 * nose, 0.864, -0.076),
        (0.76 * nose, 0.973, -0.02),
        (nose, 1, 0),
        (0.728 * length, 1, 0),
        (0.774 * length, 0.975, 0.025),
        (0.83 * length, 0.865, 0.097),
        (0.91 * length, 0.52, 0.32),
        (0.982 * length, 0.148, 0.515),
        (length, 0.045, 0.54),
    ]
    loft(
        "Two-deck shell" if double else "Pressure cabin",
        [(-x, a * r, a * h, 0, z + b * h) for x, a, b in reversed(profile)],
        paint,
        root,
        48,
        "X",
    )
    b = Panels()
    for side in (-1, 1):
        for row in range(s["decks"]):
            height = (0.385 if row else -0.197) if double else 0.057

            def point(x, k):
                return (-x, side * (r * (1 - k * k) ** 0.5 + 0.022), z + k * h)

            for j in range(int((length * 0.736 - nose) / 0.785)):
                x = nose + j * 0.785
                if j % 17 == 0:
                    continue
                b.face(
                    glass,
                    *[
                        point(
                            x + 0.17 * cos(k * pi / 4),
                            height + 0.223 / h * sin(k * pi / 4),
                        )
                        for k in range(8)
                    ],
                )
        for u in (0.15, 0.375, 0.56, 0.72):
            x = max(nose + 0.1, u * length)
            for v in [x, x + 0.99]:
                b.face(
                    steel,
                    point(v, -0.26),
                    point(v, 0.27),
                    point(v + 0.05, 0.27),
                    point(v + 0.05, -0.26),
                )
        for j in range(3):

            def windshield(i, k):
                a = 0.17 + i * 0.295
                t = 0.27 + 0.16 * k + 0.052 * i
                # position on the inclined forward loft
                x = t * nose
                for (x0, r0, b0), (x1, r1, b1) in zip(profile, profile[1:]):
                    if x0 <= x <= x1:
                        v = (x - x0) / (x1 - x0)
                        rr = r0 * (1 - v) + r1 * v + 0.012
                        return (
                            -x,
                            side * r * rr * sin(a),
                            z + h * (b0 * (1 - v) + b1 * v + rr * cos(a)),
                        )

            b.face(
                glass,
                windshield(j, 0),
                windshield(j + 0.94, 0),
                windshield(j + 0.94, 1),
                windshield(j, 1),
            )
        inscription(
            "Airline title",
            title,
            (-length * 0.295, side * (r + 0.025), z + 0.155 * h),
            (pi / 2, 0, pi if side > 0 else 0),
            min(length * 0.40 / len(title), h * 0.78),
            letter,
            root,
        )
        sweep = tan(radians(s["sweep"]))
        x0 = -length * 0.406
        out = x0 - half * sweep
        rise = half * (0.153 if typ == "787-9" else 0.112)
        w = z - h * 0.33
        blade = [
            (r * 0.58, x0, w, 0.224 * length, h * 0.29),
            (
                0.34 * half,
                x0 - 0.36 * half * sweep,
                w + 0.38,
                0.136 * length,
                h * 0.173,
            ),
            (
                0.71 * half,
                x0 - 0.71 * half * sweep,
                w + rise * 0.51,
                0.073 * length,
                0.24,
            ),
        ]
        if s["tip"] == "raked":
            blade.extend(
                [
                    (
                        0.91 * half,
                        out + 0.08 * half * sweep,
                        w + rise * 0.8,
                        0.048 * length,
                        0.14,
                    ),
                    (half, out - length * 0.035, w + rise, 0.01 * length, 0.051),
                ]
            )
        elif s["tip"] == "fence":
            blade.append((half, out, w + rise, 0.052 * length, 0.12))
            for sign in (-1, 1):
                b.face(
                    cowl,
                    (out - 1.4, side * half, w + rise),
                    (out + 1.3, side * half, w + rise),
                    (out - 1.28, side * half, w + rise + sign * 1.22),
                )
        else:
            for k in range(9):
                t = k / 8
                span = half * (0.924 + 0.076 * sin(t * pi / 2))
                blade.append(
                    (
                        span,
                        out + 1.15 - 2.25 * t,
                        w + rise * 0.86 + 2.58 * t * t,
                        length * (0.046 - 0.034 * t),
                        0.12 - 0.07 * t,
                    )
                )
        foil(root, "Swept lifting surface", blade, side, skin)
        foil(
            root,
            "Horizontal stabilizer",
            [
                (0.4, -0.854 * length, z + 0.47 * h, 0.115 * length, 0.38),
                (
                    s["tailSpan"] / 2,
                    -0.956 * length,
                    z + 0.69 * h,
                    0.038 * length,
                    0.092,
                ),
            ],
            side,
            skin,
        )
        for j in range(s["engines"] // 2):
            y = side * half * (0.329 + 0.288 * j)
            radius = s["diameter"] / 2
            x = x0 - abs(y) * sweep + 0.135 * length
            level = radius + (0.85 if r > 2 else 0.49) + j * 0.76
            powerplant(root, (x, y, level), radius, cowl, glass)
            loft(
                "Pylon",
                [
                    (level, 0.97, 0.19, x - 1.5 * radius, y),
                    (w + 1.7 * j, 2.32, 0.22, x - 2.07 * radius, y),
                ],
                skin,
                root,
                12,
            )
    b.finish("Flight deck, cabin ports and seams", root)
    fin(root, s, palette[1:], code, paint)
    wheels(root, s)
    return root


def deploy(config, planes):
    groups = {}
    for p in planes:
        typ, code = p["type"], p["airline"]
        name = code + " " + typ + " • " + p["stand"]
        if p["registration"]:
            obj = airframe(name, (*p["nose"], 0), p["registration"])
        else:
            if (typ, code) not in groups:
                master = model(typ, config["types"][typ], code, config["paint"][code])
                group = bpy.data.collections.new(name + " • master")
                for part in [master, *master.children_recursive]:
                    group.objects.link(part)
                    scene.collection.objects.unlink(part)
                groups[typ, code] = group
            obj = pivot(name, (*p["nose"], 0))
            obj.instance_type = "COLLECTION"
            obj.instance_collection = groups[typ, code]
        obj.rotation_euler.z = p["yaw"]
        obj["fleet_family"] = typ
        obj["fleet_airline"] = code
        obj["fleet_position"] = p["stand"]
        obj["fleet_registration"] = p["registration"]
        for f, (x, y, a) in enumerate(p.get("track", [])):
            obj.location = (x, y, -0.05)
            obj.rotation_euler.z = a
            key(obj, f, "location", "rotation_euler")
    scene["stands_occupied"] = sum("track" not in p for p in planes)
