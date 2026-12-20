"""Original 737-8 study. +X towards nose, longitudinal stations measured aft.
Boeing D6-38A004 Rev K 2.2.2 and 2.3.2 set principal dimensions only.
"""

from itertools import pairwise
from math import copysign, cos, pi, sin, sqrt, tau

import bmesh
import bpy
from aircraft import foil
from finishes import finish
from kit import (
    ball,
    beam,
    box,
    cyl,
    dark,
    inscription,
    lathe,
    line,
    loft,
    mat,
    mesh,
    pivot,
    ring,
    rubber,
    silver,
    steel,
)
from turbine import cascade

# Longitudinal station, half breadth, vertical radius, centre above pavement
sections = [
    (0, 0.035, 0.035, 2.99),
    (0.09, 0.32, 0.25, 3),
    (0.29, 0.58, 0.47, 3),
    (0.68, 0.87, 0.68, 3.01),
    (1.25, 1.18, 0.98, 3.04),
    (1.94, 1.41, 1.26, 3.12),
    (2.6, 1.59, 1.57, 3.22),
    (3.4, 1.75, 1.82, 3.3),
    (4.4, 1.84, 1.96, 3.37),
    (5.6, 1.88, 2.005, 3.39),
    (28.5, 1.88, 2.005, 3.39),
    (30, 1.867, 1.98, 3.409),
    (32.1, 1.79, 1.766, 3.59),
    (34, 1.53, 1.43, 3.87),
    (35.5, 1.21, 1.1, 4.14),
    (37.2, 0.82, 0.709, 4.45),
    (38.2, 0.54, 0.45, 4.60),
    (38.95, 0.32, 0.24, 4.72),
    (39.12, 0.19, 0.16, 4.73),
]


def skin(x, side, a, extra=0.018):
    for p, q in pairwise(sections):
        if x <= q[0]:
            r, h, z = [
                u + (v - u) * (x - p[0]) / (q[0] - p[0]) for u, v in zip(p[1:], q[1:])
            ]
            return (-x, side * (r + extra) * cos(a), z + (h + extra) * sin(a))
    raise ValueError("station outside hull")


def patch(root, name, material, pts, n):
    return mesh(
        name,
        pts,
        [(i, i + 1, i + n + 1, i + n) for i in range(len(pts) - n) if (i + 1) % n],
        material,
        parent=root,
        smooth=True,
    )


def outline(x, z, w, h, n=32):
    for i in range(n):
        t = tau * i / n
        yield (
            x + w * copysign(abs(cos(t)) ** 0.36, cos(t)),
            z + h * copysign(abs(sin(t)) ** 0.36, sin(t)),
        )


def gear(root, station, y, nose):
    r = 0.343 if nose else 0.558
    for s in [-1, 1]:
        p = (-station, y + s * (0.164 if nose else 0.248), r)
        cyl(
            "Radial tread",
            p,
            r,
            0.236 if nose else 0.393,
            finish("tyre"),
            root,
            (pi / 2, 0, 0),
            44,
            r * 0.117,
        )
        rim = p[1] + s * (0.122 if nose else 0.199)
        for k, material in enumerate([steel, dark, silver]):
            cyl(
                "Wheel hub",
                (-station, rim + s * 0.013 * k, r),
                r * (0.57 - 0.17 * k),
                0.018,
                material,
                root,
                (pi / 2, 0, 0),
            )
        for radius in (0.64, 0.81):
            line(
                "Shoulder rib",
                [
                    (
                        -station + r * radius * cos(i * tau / 48),
                        rim - s * 0.004,
                        r + r * radius * sin(i * tau / 48),
                    )
                    for i in range(48)
                ],
                0.009,
                rubber,
                root,
                True,
            )
        for j in range(8):
            cyl(
                "Lug",
                (
                    -station + 0.4 * r * cos(j * pi / 4),
                    rim + s * 0.024,
                    r + 0.4 * r * sin(j * pi / 4),
                ),
                0.028,
                0.012,
                steel,
                root,
                (pi / 2, 0, 0),
                8,
            )
    # Restrained to the parked pose. The blocks remain on the apron.
    if nose:
        for sign in [-1, 1]:
            x = -station + sign * 0.316
            box(
                "Chock", (x, y, 0.06), (0.095, 0.664, 0.111), mat("f0ab20"), root, 0.013
            )
            for k in [-1, 1]:
                box(
                    "Chock band",
                    (x, k * 0.18, 0.06),
                    (0.096, 0.072, 0.115),
                    rubber,
                    root,
                )
    for side in [-1, 1]:
        line(
            "Brake line",
            [
                (-station + 0.105, y + side * 0.065, 1.56),
                (-station + 0.17, y + side * 0.068, 1.05),
                (-station + 0.091, y + side * 0.084, r + 0.06),
                (-station, y + side * 0.105, r),
            ],
            0.017,
            rubber,
            root,
        )
    for z in (r + 0.15, 1.08, 1.38):
        cyl("Gland", (-station, y, z), 0.139, 0.051, steel, root)
    for z, rad in [(r + 0.34, 0.086), (1.31, 0.12)]:
        cyl("Oleo", (-station, y, z), rad, 0.77, silver, root)
    beam(
        "Brace", (-station, y, r + 0.11), (-station + 0.9, y, 1.71), 0.075, steel, root
    )
    if nose:
        for s in [-1, 1]:
            box(
                "Bay door",
                (-station + 0.23, s * 0.35, 1.29),
                (0.69, 0.03, 0.35),
                silver,
                root,
            )
    else:
        beam(
            "Trailing link",
            (-station, y, r + 0.16),
            (-station - 1, y * 0.5, 1.55),
            0.074,
            steel,
            root,
        )


def engine(root, side, paint):
    g = pivot("LEAP nacelle", (-13, side * 4.82, 1.675), root)
    lathe(
        "Rolled intake lip",
        [
            (0.04, 1.006),
            (0.036, 1.063),
            (-0.062, 1.135),
            (-0.25, 1.168),
            (-0.27, 0.945),
            (-0.07, 0.98),
        ],
        finish("alloy"),
        g,
    )
    lathe(
        "Inlet acoustic lining",
        [(-0.19, 0.959), (-0.25, 1.17), (-1, 1.16), (-0.98, 0.89)],
        dark,
        g,
    )
    # Chevron skirt with tapered trailing edge and exposed core.
    profile = [
        (-0.246, 1.169),
        (-0.58, 1.207),
        (-1.57, 1.202),
        (-2.34, 1.13),
        (-3.0, 1.047),
        (-3.10, 1.013),
        (-3.10, 0.974),
        (-2.97, 0.968),
        (-1.15, 0.904),
    ]
    cowling = lathe("Serrated aft cowl", profile, paint, g, 120)
    for v in cowling.data.vertices:
        if v.co.x < -3.05:
            v.co.x -= 0.245 * (1 - cos(tau * (v.index % 12) / 12)) * 0.5
    for x, r in [(-0.59, 1.208), (-1.59, 1.201), (-2.339, 1.131)]:
        ring("Cowl latch seam", x, r, 0.014, 0.008, steel, g)
    lathe(
        "Exhaust shroud",
        [(-2.6, 0.66), (-3.8, 0.582), (-4.17, 0.47), (-4.17, 0.409), (-3, 0.48)],
        steel,
        g,
    )
    loft(
        "Tail plug",
        [(-4.83, 0.06, 0.06), (-4.03, 0.32, 0.32), (-3, 0.34, 0.34)],
        dark,
        g,
        48,
        "X",
    )
    for a in (-0.49, 0.71, 1.37):
        line(
            "Service panel",
            [
                (x, side * (rad + 0.007) * cos(a), (rad + 0.007) * sin(a))
                for x, rad in profile[1:5]
            ],
            0.008,
            steel,
            g,
        )
    for j in range(10):
        a = (j + 0.5) * tau / 10
        beam(
            "Core strut",
            (-3.006, 0.634 * cos(a), 0.634 * sin(a)),
            (-2.97, 0.979 * cos(a + 0.14), 0.979 * sin(a + 0.14)),
            0.031,
            steel,
            g,
            8,
        )
    ring("Exhaust rim", -4.166, 0.476, 0.038, 0.064, finish("alloy"), g)
    fan = pivot("Fan axis", (-0.83, 0, 0), g)
    fan["state"] = "Parked · stopped"
    fan.lock_rotation = (False, True, True)
    cyl("Fan shadow", (-1.08, 0, 0), 0.94, 0.04, rubber, g, (0, pi / 2, 0))
    cascade(fan, 0.177, 0.934, 0.384, 18, steel, 0.155, 0.81)
    loft(
        "Spinner",
        [(0, 0.234, 0.234), (0.29, 0.177, 0.177), (0.416, 0.04, 0.04)],
        dark,
        fan,
        40,
        "X",
    )
    loft(
        "Pylon",
        [
            (-4, 0.063, 0.16, 0, 1.23),
            (-2.7, 0.18, 0.548, 0, 1.18),
            (-1.38, 0.17, 0.196, 0, 1.22),
            (-0.99, 0.04, 0.056, 0, 1.21),
        ],
        paint,
        g,
        24,
        "X",
    )
    for i in range(5):
        box(
            "Latch",
            (-0.6 - i * 0.49, side * (1.182 - 0.02 * i), -0.139),
            (0.088, 0.029, 0.038),
            silver,
            g,
        )


def airframe(name, position, registration=None):
    root = pivot(name, position, rot=(0, 0, -pi / 2))
    paint = finish("enamel")
    paint.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.32
    oxide = mat("b1b6bd", 0.51, 0.36)
    ink = finish("cabin glass")
    navy = mat("00579e", 0.16, 0.28)
    orange = mat("f86912", 0.18, 0.28)
    scheme = [mat(c, 0.18, 0.29) for c in ("99d2e9", "5fb5e3", "1299d3", "0076bb")]
    body = loft(
        "Pressure shell",
        [(-x, w, h, 0, z) for x, w, h, z in reversed(sections)],
        paint,
        root,
        88,
        "X",
    )
    body["detail"] = "Hero" if registration else "Midground"
    cyl("APU nozzle", (-39.13, 0, 4.73), 0.136, 0.062, dark, root, (0, pi / 2, 0))
    gear(root, 4.09, 0, True)
    for side in (-1, 1):
        gear(root, 19.69, side * 2.86, False)
        # Inclined front screens, sliding side panes and tapered aft windows.
        for x0, x1, angle, angle_end in [
            (1.53, 2.25, 1.541, 0.869),
            (2.25, 2.93, 0.846, 0.576),
            (2.93, 3.54, 0.557, 0.398),
        ]:
            pts = []
            for j in range(9):
                u = j / 8
                a = angle + (angle_end - angle) * u
                x = x0 + (x1 - x0) * u
                pts.extend(
                    [
                        skin(x, side, a - 0.141, 0.027),
                        skin(x + 0.43 - 0.19 * (x - 1.53), side, a + 0.195, 0.029),
                    ]
                )
            patch(root, "Windshield", finish("cabin glass", "152535"), pts, 2)
            line(
                "Windscreen rubber",
                pts[::2] + pts[1::2][::-1],
                0.023,
                finish("gasket"),
                root,
                True,
            )
        if side < 0:
            for mid, w in [(9.1, 0.83), (26.88, 0.86)]:
                line(
                    "Freight hatch",
                    [
                        skin(x, side, a, 0.019)
                        for x, a in outline(mid, -0.587, w, 0.331, 48)
                    ],
                    0.012,
                    steel,
                    root,
                    True,
                )
                for delta in [-0.22, 0.22]:
                    line(
                        "Cargo latch",
                        [
                            skin(mid + delta + u, side, -0.42, 0.032)
                            for u in [-0.068, 0.068]
                        ],
                        0.026,
                        steel,
                        root,
                    )
        for x in (2.9, 3.26):
            beam(
                "Probe",
                skin(x, side, 0.06, 0.004),
                skin(x - 0.16, side, 0.06, 0.17),
                0.018,
                steel,
                root,
            )
        for x in [4.21, 8.6, 12.4, 17.7, 21.1, 25.6, 30.24, 34.6]:
            line(
                "Circumferential joint",
                [skin(x, side, i * pi / 52, 0.004) for i in range(-26, 27)],
                0.006,
                oxide,
                root,
            )
        for i in range(46):
            x = 6.11 + i * 0.57
            if 16.43 < x < 18.14 or i == 13:
                continue
            # Stepped reveals put the pane behind its gasket. Avoid a separate
            # high-poly Boolean per window on a shallow curved shell.
            pts = []
            n = 20
            for w, h, d in [
                (0.161, 0.112, 0.008),
                (0.146, 0.102, 0.048),
                (0.128, 0.089, 0.046),
                (0.118, 0.079, 0.023),
            ]:
                pts.extend(
                    skin(dx, side, dz, d) for dx, dz in outline(x, 0.137, w, h, n)
                )
            obj = mesh(
                "Window reveal",
                pts,
                [
                    (
                        k * n + j,
                        k * n + (j + 1) % n,
                        (k + 1) * n + (j + 1) % n,
                        (k + 1) * n + j,
                    )
                    for k in range(3)
                    for j in range(n)
                ],
                oxide,
                parent=root,
            )
            obj.data.materials.append(finish("gasket"))
            for face in list(obj.data.polygons)[n:]:
                face.material_index = 1
            mesh(
                "Cabin pane",
                pts[-n:],
                [tuple(range(n))],
                ink if i % 13 not in (3, 4) else finish("cabin glass", "64707a"),
                parent=root,
            )
        for x in [5.03, 16.85, 17.72, 32.12]:
            over = 10 < x < 20
            line(
                "Plug door gasket",
                [
                    skin(dx, side, dz, 0.027)
                    for dx, dz in outline(
                        x,
                        0.226 if over else 0.251,
                        0.335 if over else 0.43,
                        0.28 if over else 0.53,
                    )
                ],
                0.018,
                steel,
                root,
                True,
            )
            line(
                "Door latch",
                [skin(x + i, side, 0.08, 0.044) for i in (-0.12, 0.12)],
                0.034,
                oxide,
                root,
            )
            if over:
                v = [
                    skin(xx, side, a, 0.043)
                    for xx, a in outline(x, 0.137, 0.134, 0.09, 16)
                ]
                mesh("Exit pane", v, [tuple(range(16))], ink, parent=root)
                continue
            v = [
                skin(xx, side, a, 0.043)
                for xx, a in outline(x, 0.274, 0.115, 0.062, 16)
            ]
            mesh("Door pane", v, [tuple(range(16))], ink, parent=root)
        if registration is not None:
            # Original lettering set as curved geometry over the airframe.
            for text, centre, size, m in [
                ("fly", 7.63 if side > 0 else 13.45, 3.13, orange),
                ("dubai", 11.99 if side > 0 else 9.09, 3.01, navy),
                (registration, 28.88, 0.456, navy),
            ]:
                if not text:
                    continue
                label = inscription(
                    "Paint · " + text, text, (0, 0, 0), (0, 0, 0), size, m, root
                )
                label.data.space_character = 1.01
                label.data.offset = 0.018
                label.data.extrude = 0
                graph = bpy.context.evaluated_depsgraph_get()
                data = bpy.data.meshes.new_from_object(label.evaluated_get(graph))
                bpy.data.objects.remove(label, do_unlink=True)
                from kit import add

                bm = bmesh.new()
                bm.from_mesh(data)
                bmesh.ops.triangulate(bm, faces=list(bm.faces))
                bmesh.ops.subdivide_edges(
                    bm, edges=list(bm.edges), cuts=5, use_grid_fill=True
                )
                bm.to_mesh(data)
                bm.free()
                for vertex in data.vertices:
                    u, v, _ = vertex.co
                    vertex.co = skin(
                        centre + side * u,
                        side,
                        (v + (0.421 if size > 1 else -0.49)) / 2,
                        0.013,
                    )
                add("Livery · " + text, data, parent=root)
            for j, m in enumerate([orange, *scheme]):
                pts = []
                for k in range(50):
                    a = -1.56 + k * 0.042
                    x = 28.79 + 1.2 * (a + 1.56) ** 1.45 + j * 0.88
                    if x > 38.1:
                        break
                    pts.extend(
                        [
                            skin(x + dx, side, a, 0.019)
                            for dx in (0, 0.51 if not j else 0.778)
                        ]
                    )
                patch(root, "Tail wash", m, pts, 2)
        # Swept, cambered wings with separate slats, flap boundaries and track fairings.
        plan = [
            (1.13, 16.9, 2.66, 8.38, 0.55),
            (4.82, 18.18, 2.99, 6.15, 0.34),
            (7.35, 18.89, 3.17, 4.34, 0.265),
            (13.55, 21.21, 3.76, 2.52, 0.173),
            (16.55, 22.33, 4.045, 1.47, 0.09),
        ]
        foil(root, "Wing", [(y, -x, z, ch, r) for y, x, z, ch, r in plan], side, oxide)
        for a in [0.13, 0.66, 0.78, 0.93]:
            line(
                "Wing panel",
                [
                    (
                        -x + (0.5 - a) * ch,
                        side * y,
                        z
                        + r * (2 * sqrt(a * (1 - a)) * (0.28 + (1 - a) * 0.78) + 0.08)
                        + 0.012,
                    )
                    for y, x, z, ch, r in plan
                ],
                0.014,
                steel,
                root,
            )
        for left, right in pairwise(plan):
            for t in (0.03, 0.36, 0.69):
                y, x, z, ch, r = [a + t * (b - a) for a, b in zip(left, right)]
                line(
                    "Spoiler separation",
                    [
                        (
                            -x + (0.5 - f) * ch,
                            side * y,
                            z
                            + r
                            * (2 * sqrt(f * (1 - f)) * (0.28 + (1 - f) * 0.78) + 0.08)
                            + 0.013,
                        )
                        for f in (0.51, 0.57, 0.62, 0.68, 0.73, 0.78)
                    ],
                    0.011,
                    steel,
                    root,
                )
        for y, x, z, ch, r in plan[1:4]:
            loft(
                "Flap guide",
                [
                    (-x - 2.99, 0.012, 0.012, side * y, z - 0.28),
                    (-x - 1.3, 0.15, 0.19, side * y, z - 0.233),
                    (-x + 0.2, 0.109, 0.14, side * y, z - 0.154),
                ],
                paint,
                root,
                20,
                "X",
            )
        for sign in [-1, 1]:
            if sign < 0 and not registration:
                continue
            foil(
                root,
                "Split tip",
                [
                    (16.52, -22.33, 4.045, 1.47, 0.09),
                    (16.96, -22.65, 4.045 + sign * 0.21, 1.38, 0.07),
                    (17.96, -23.89, 5.9 if sign == 1 else 2.98, 0.79, 0.036),
                ],
                side,
                (orange if sign == 1 else navy) if registration is not None else oxide,
            )
        ball(
            "Position light",
            (-21.88, side * 16.87, 4.13),
            (0.108, 0.077, 0.072),
            mat("e82311" if side == 1 else "24ec84", glow=2),
            root,
        )
        foil(
            root,
            "Stabilizer",
            [(0.45, -35.42, 4.72, 4.02, 0.27), (7.175, -38.93, 5.47, 1.08, 0.067)],
            side,
            oxide,
        )
        engine(root, side, paint)
    # Swept vertical stabilizer, crest and curved painted ribbons.
    loft(
        "Vertical fin",
        [
            (4.83, 5.07, 0.29, -33.53, 0),
            (5.57, 3.34, 0.29, -34.48, 0),
            (6.25, 2.64, 0.24, -35.16, 0),
            (11.92, 1.011, 0.112, -38.05, 0),
            (12.21, 0.776, 0.072, -38.23, 0),
        ],
        scheme[2] if registration is not None else paint,
        root,
        48,
    )
    if registration is not None:
        for side in (-1, 1):
            for i, m in enumerate([scheme[0], paint, scheme[1], paint, navy, orange]):
                pts = []
                for k in range(31):
                    u = k / 30
                    z = 5.41 + u * (6.5 if i < 5 else 2.56)
                    x = 30.91 + 1.37 * i + (5.99 - 1.07 * i) * (1 - (1 - u) ** 1.88)
                    if x > 37.76 + 0.204 * (z - 5.4):
                        break
                    y = side * (0.295 - 0.024 * (z - 5.4))
                    pts.extend(
                        [
                            (-x, y, z),
                            (
                                -x - (0.16 if i in (1, 3) else 0.47) * (1 - u * 0.78),
                                y,
                                z,
                            ),
                        ]
                    )
                patch(root, "Fin wave", m, pts, 2)
    ball("SATCOM fairing", (-24.6, 0, 5.346), (1.08, 0.633, 0.255), paint, root)
    for x in [10.2, 25.41]:
        box(
            "VHF blade",
            (-x, 0, 5.56),
            (0.215, 0.038, 0.34),
            paint,
            root,
            0.018,
            (0, -0.45, 0),
        )
    ball(
        "Beacon",
        (-14.52, 0, 5.415),
        (0.13, 0.088, 0.076),
        mat("ed250d", glow=0.65),
        root,
    )
    return root
