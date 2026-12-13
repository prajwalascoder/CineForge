"""Original models for the fictional Northwell pumped storage station."""

from math import cos, pi, sin

from kit import (
    ball,
    beam,
    box,
    ivory,
    key,
    light,
    line,
    mat,
    mesh,
    pivot,
    scene,
    smooth,
    tau,
)
from mathutils import Vector, noise

orange = mat("f4591d", 0.16, 0.33)
saffron = mat("ffa62b", 0.22, 0.31)
concrete = mat("838e90", 0.03, 0.82, 1.8)
slate = mat("2a454e", 0.22, 0.61, 6)
ochre = mat("ab441b", 0.28, 0.51, 3)
lit = mat("ffb653", glow=3.1)
ice = mat("b8f5ff", glow=1.95)
alert = mat("ff3110", glow=2.6)
sea = mat("0c3846", 0.28, 0.48, 0.52)
brass = mat("bd7429", 0.62, 0.26)
front = (pi / 2, 0, 0)


def pin(name, point, parent):
    return pivot("pin_" + name, point, parent)


def set_lights(env, power, warm, s, evaluate, fps, length):
    light("Raking sun", "SUN", (-6, -4, 8), warm, 2.38 * power, 0.04)
    if env == "gallery":
        from gallery import hall

        hall(evaluate, fps, length)
    if scene.cycles.max_bounces > 1:
        light("Bounce", "AREA", (0, -7, 8), "acdffa", 630 * power, 6)


def construct(asset, root, sample, fps, length):
    if asset == "landform":
        return relief(root, sample, fps, length)
    if asset == "station":
        from station import exterior

        return exterior(root, sample, fps, length)
    from machine import hoist, section

    if asset == "solo_lift":
        return section(root, sample, fps, length, solo=True)
    return (section if asset == "lift" else hoist)(root, sample, fps, length)


def relief(root, sample, fps, length):
    # Fictional raised relief with a sinuous fjord and hypsometric bands.
    def coast(x):
        return 0.62 * sin(x * 0.93) + 0.45 * sin(x * 1.73) + 0.27 * x

    def height(x, y):
        d = abs(y - coast(x))
        h = noise.fractal(Vector((x * 0.55, y * 0.55, 0.27)), 0.74, 2.16, 4)
        return max(
            -0.14, (0.42 + 0.68 * h) * smooth((d - 0.18) / 2) + 0.087 * h - 0.044
        )

    steps = 202
    verts = []
    faces = []
    for j in range(steps):
        for i in range(steps):
            x = (i / steps - 0.5) * 24
            y = (j / steps - 0.5) * 18
            verts.append((x, y, height(x, y)))
            if i * j:
                n = len(verts) - 1
                faces.extend([(n - steps - 1, n - steps, n), (n - steps - 1, n, n - 1)])
    bands = [
        "264851",
        "30595b",
        "355d5e",
        "406967",
        "4a706a",
        "567a72",
        "5d837a",
        "86a092",
        "95ab9e",
        "aec3b4",
        "c7d7c6",
        "f0ede0",
    ]
    field = mesh("Northwell • relief", verts, faces, mat(bands[0]), parent=root)
    for c in bands[1:]:
        field.data.materials.append(mat(c))
    for poly in field.data.polygons:
        poly.material_index = min(len(bands) - 1, max(0, int(poly.center.z * 13)))
    box("Inlet", (0, 0, -0.08), (30, 24, 0.16), mat("0e293a", 0.09, 0.75), root)
    for i in range(-9, 10):
        for a, b in [
            ((i, -9, 0.004), (i, 9, 0.004)),
            ((-10, i, 0.005), (10, i, 0.005)),
        ]:
            beam("Survey grid", a, b, 0.004, mat("224252"), root, 6)
    points = []
    for i in range(97):
        x = -4.28 + 6 * i / 96
        y = coast(x)
        points.append((x, y, 0.091))
    route = line("Approach by water", points, 0.033, lit, root)
    marker = pin("launch", points[0], root)
    ball("Position", (0, 0, 0), (0.098,) * 3, ice, marker)
    end = (1.72, coast(1.72) + 0.32, 0.104)
    pin("plant", end, root)
    for i in (0, 1):
        radius = 0.16 + i * 0.081
        line(
            "Destination",
            [
                (
                    end[0] + radius * cos(j * tau / 56),
                    end[1] + radius * sin(j * tau / 56),
                    0.117,
                )
                for j in range(56)
            ],
            0.019,
            lit if not i else ivory,
            root,
            True,
        )
    box("Site", end, (0.164, 0.164, 0.155), orange, root)
    for f in range(length):
        u = smooth((f / (length - 1) - 0.06) / 0.78)
        route.data.bevel_factor_end = max(0.001, u)
        key(route.data, f, "bevel_factor_end")
        n = min(95, int(96 * u))
        marker.location = Vector(points[n]).lerp(Vector(points[n + 1]), 96 * u - n)
        key(marker, f, "location")
    return (0, 0, 0), 12
