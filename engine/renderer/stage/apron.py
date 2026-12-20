"""Unbranded ground support gear, in metres. Vehicles face local +X."""

from math import atan2, cos, pi, sin

from finishes import finish
from kit import beam, box, cyl, dark, key, line, mat, pivot, rubber, silver, steel

paint = finish("fleet")
trim = finish("vinyl")
yellow = finish("fleet", "eaac2b")
red = mat("a72419", 0.38, 0.18)
lamp = mat("ffad19", 0.06, 0.22, glow=0.42)
glass = finish("cabin glass")
reflector = finish("retroreflective")


def roll(body, wheels, travel, end, *, yaw=0, ramp=0.28):
    """Ramp in and out with a constant-speed middle. Integrate wheel travel
    and the steering arc on the same clock, including inner/outer wheels."""
    origin = body.location.copy()
    heading = body.rotation_euler.z
    curvature = yaw / travel if travel else 0
    if not 0 < ramp <= 0.5 or abs(curvature) > 1 / 7:
        raise ValueError("Check acceleration or vehicle turning radius")
    for f in range(end + 1):
        t = f / end
        if t < ramp:
            d = t * t / (2 * ramp)
        elif t > 1 - ramp:
            d = 1 - ramp - (1 - t) ** 2 / (2 * ramp)
        else:
            d = t - ramp / 2
        d *= travel / (1 - ramp)
        a = heading + d * curvature
        if curvature:
            body.location.x = origin.x + (sin(a) - sin(heading)) / curvature
            body.location.y = origin.y + (cos(heading) - cos(a)) / curvature
        else:
            body.location.x = origin.x + d * cos(heading)
            body.location.y = origin.y + d * sin(heading)
        body.rotation_euler.z = a
        key(body, f, "location", "rotation_euler")
        for o, r in wheels:
            x, y, _ = o.location
            lateral = curvature * x
            longitudinal = 1 - curvature * y
            o.rotation_euler.z = atan2(lateral, longitudinal)
            o.rotation_euler.y = (
                d * (lateral * lateral + longitudinal * longitudinal) ** 0.5 / r
            )
            key(o, f, "rotation_euler")


def fittings(body, cab, half, roof, rear, front):
    for side in (-1, 1):
        y = side * half
        beam(
            "Mirror stalk",
            (cab + 0.39, y, roof - 0.22),
            (cab + 0.57, y * 1.26, roof - 0.19),
            0.025,
            dark,
            body,
        )
        box(
            "Wing mirror",
            (cab + 0.57, y * 1.26, roof - 0.34),
            (0.09, 0.2, 0.33),
            trim,
            body,
            0.035,
        )
        box(
            "Mirror insert",
            (cab + 0.52, y * 1.26, roof - 0.34),
            (0.014, 0.162, 0.28),
            silver,
            body,
        )
        box(
            "Belt moulding",
            (cab, y * 1.016, roof - 0.71),
            (1.25, 0.045, 0.066),
            trim,
            body,
        )
        box(
            "Pull handle",
            (cab - 0.39, y * 1.028, roof - 0.803),
            (0.209, 0.043, 0.039),
            trim,
            body,
        )
        box("Lamp bezel", (front, side * 0.61, 0.54), (0.062, 0.45, 0.224), trim, body)
        box(
            "Low beam",
            (front + 0.037, side * 0.58, 0.54),
            (0.041, 0.31, 0.137),
            reflector,
            body,
        )
        box(
            "Signal lens",
            (front + 0.037, side * 0.775, 0.54),
            (0.041, 0.091, 0.137),
            lamp,
            body,
        )
        box(
            "Tail cluster", (rear, side * 0.711, 0.505), (0.09, 0.38, 0.129), trim, body
        )
        for k, m in enumerate((red, lamp, red)):
            box(
                "Lens",
                (rear - 0.052, side * (0.59 + 0.114 * k), 0.505),
                (0.024, 0.102, 0.104),
                m,
                body,
            )
    for j in range(4):
        box(
            "Radiator slat",
            (front + 0.002, 0, 0.641 + 0.062 * j),
            (0.035, 0.71, 0.039),
            dark,
            body,
        )
    cyl("Beacon collar", (cab, 0, roof + 0.057), 0.099, 0.114, dark, body)
    cyl(
        "Rotating beacon lens",
        (cab, 0, roof + 0.164),
        0.081,
        0.118,
        lamp,
        body,
        edge=0.017,
    )


def lift_truck(body, extended=False):
    """Cab-over high loader with scissor stage, rear shutters and insulated body."""
    base = 2.06 if extended else 1.19
    box("Frame rails", (0, 0, 0.559), (6, 1.84, 0.373), trim, body, 0.075)
    box("Cab skirt", (1.98, 0, 0.934), (2.04, 1.946, 0.94), paint, body, 0.124)
    box(
        "Raked windscreen",
        (2, 0, 1.735),
        (1.92, 1.86, 0.883),
        glass,
        body,
        0.119,
        rot=(0, -0.105, 0),
    )
    box("Cap", (1.936, 0, 2.195), (2.081, 1.99, 0.19), paint, body, 0.078)
    for s in (-1, 1):
        for x in (1.09, 1.69, 2.89):
            beam(
                "Pillar",
                (x + 0.048, s * 0.914, 1.321),
                (x - 0.038, s * 0.914, 2.172),
                0.045,
                paint,
                body,
            )
        box("Footboard", (1.079, s * 0.934, 0.572), (0.58, 0.264, 0.103), steel, body)
        box("Impact strip", (2, s * 0.983, 1.128), (1.86, 0.028, 0.094), yellow, body)
        for i in range(2):
            beam(
                "Scissor jack",
                (-2.41 + 2.71 * i, s * 0.72, 0.746),
                (0.30 - 2.71 * i, s * 0.72, base),
                0.092,
                steel,
                body,
            )
        cyl(
            "Scissor pivot",
            (-1.055, s * 0.737, (base + 0.746) / 2),
            0.139,
            0.225,
            yellow,
            body,
            (pi / 2, 0, 0),
        )
        box("Bed rail", (-1.08, s * 0.944, base), (4.05, 0.117, 0.134), steel, body)
        for k in range(6):
            box(
                "Conspicuity tape",
                (-2.747 + 0.63 * k, s * 1.039, base + 0.12),
                (0.612, 0.023, 0.081),
                red if k % 2 else reflector,
                body,
            )
        for i in range(15):
            box(
                "Insulated panel seam",
                (-2.91 + 0.259 * i, s * 1.026, base + 1.104),
                (0.027, 0.026, 1.894),
                silver,
                body,
            )
    box(
        "Insulated box",
        (-1.078, 0, base + 1.078),
        (4.004, 2.05, 2.13),
        paint,
        body,
        0.054,
    )
    box("Shutter recess", (-3.09, 0, base + 1.062), (0.051, 1.848, 1.95), trim, body)
    for i in range(16):
        box(
            "Roller slat",
            (-3.132, 0, base + 0.172 + i * 0.117),
            (0.056, 1.79, 0.108),
            finish("powder"),
            body,
        )
    for s in (-1, 1):
        box(
            "Corner rail",
            (-3.139, s * 0.942, base + 1.072),
            (0.104, 0.088, 2.163),
            silver,
            body,
        )
        box(
            "Shutter grip",
            (-3.181, s * 0.45, base + 0.34),
            (0.052, 0.31, 0.052),
            dark,
            body,
        )
        box(
            "Retro stripe",
            (-3.192, s * 0.947, base + 1),
            (0.016, 0.053, 1.787),
            red,
            body,
        )
    box("Kick plate", (-3.19, 0, base - 0.13), (0.181, 1.902, 0.27), steel, body)
    for i in range(15):
        box(
            "Hazard stripe",
            (-3.29, -0.875 + i * 0.125, base - 0.13),
            (0.024, 0.111, 0.224),
            yellow if i % 2 else trim,
            body,
            rot=(0.42, 0, 0),
        )
    for x in (-2.17, 2.003):
        for side in (-1, 1):
            tyre(body, x, side * 0.965, 0.425)
    fittings(body, 2.014, 0.969, 2.29, -3.013, 3.015)


def tyre(body, x, y, r):
    wheel = pivot("Axle", (x, y, r), body)
    sign = 1 if y > 0 else -1
    for k, (rad, offset, m) in enumerate(
        (
            (1, 0, finish("tyre")),
            (0.649, 0.134, steel),
            (0.524, 0.151, dark),
            (0.43, 0.17, silver),
            (0.225, 0.188, trim),
        )
    ):
        cyl(
            "Road wheel",
            (0, offset * sign * r, 0),
            r * rad,
            0.426 * r,
            m,
            wheel,
            (pi / 2, 0, 0),
            28,
            0.059 * r if not k else 0,
        )
    for j in range(6):
        cyl(
            "Nut",
            (
                0.321 * r * cos(j * pi / 3),
                sign * 0.396 * r,
                0.321 * r * sin(j * pi / 3),
            ),
            0.045 * r,
            0.1 * r,
            dark,
            wheel,
            (pi / 2, 0, 0),
            6,
        )
    return wheel


def loader(x, y, direction):
    body = pivot("Belt loader", (x, y, 0), rot=(0, 0, direction))
    box("Diesel chassis", (0, 0, 0.46), (4.92, 1.66, 0.44), paint, body, 0.075)
    box("Power pack", (-0.41, 0.74, 0.874), (1.96, 0.62, 0.701), yellow, body, 0.11)
    for side in (-1, 1):
        for xx in (-1.61, 1.69):
            tyre(body, xx, 0.86 * side, 0.329)
        beam(
            "Lift",
            (-0.96, side * 0.47, 0.56),
            (1.27, side * 0.47, 1.97),
            0.061,
            steel,
            body,
        )
        beam(
            "Link",
            (1.51, side * 0.47, 0.4),
            (-0.21, side * 0.47, 1.47),
            0.066,
            steel,
            body,
        )
    conveyor = pivot("Belt articulation", (0, -0.14, 1.65), body, rot=(0, -0.291, 0))
    box("Belt", (0, 0, 0), (7.12, 1.066, 0.163), rubber, conveyor, 0.059)
    for side in (-1, 1):
        box("Track", (0, side * 0.58, 0), (7.23, 0.112, 0.25), paint, conveyor)
        for j in range(5):
            cyl(
                "Post",
                (-1.81 + j * 1.26, side * 0.586, 0.49),
                0.026,
                0.92,
                yellow,
                conveyor,
                n=10,
            )
        beam(
            "Grab rail",
            (-1.82, side * 0.586, 0.938),
            (3.25, side * 0.586, 0.938),
            0.032,
            yellow,
            conveyor,
        )
    for i in range(19):
        box("Cleat", (-3.46 + i * 0.38, 0, 0.089), (0.035, 1, 0.019), trim, conveyor)


def generator(x, y):
    root = pivot("Ground power unit", (x, y, 0))
    box("Trailer", (0, 0, 0.446), (2.92, 1.57, 0.25), steel, root, 0.062)
    box(
        "Acoustic housing", (-0.14, 0, 1.012), (2.451, 1.43, 1.061), yellow, root, 0.076
    )
    for sign in (-1, 1):
        tyre(root, -0.43, 0.75 * sign, 0.318)
        box("Access door", (0.39, sign * 0.72, 1), (0.954, 0.026, 0.849), paint, root)
        for j in range(8):
            box(
                "Cooling louvre",
                (-0.784, sign * 0.73, 0.78 + j * 0.063),
                (0.748, 0.041, 0.043),
                trim,
                root,
            )
        beam("A frame", (1.24, 0.65 * sign, 0.42), (2.32, 0, 0.34), 0.046, steel, root)
    cyl("Jack", (1.43, 0, 0.244), 0.048, 0.488, steel, root)
    line(
        "Stowed cable",
        [(-1.41, 0.36 * cos(t * 0.22), 0.99 + 0.36 * sin(t * 0.22)) for t in range(30)],
        0.041,
        rubber,
        root,
    )
