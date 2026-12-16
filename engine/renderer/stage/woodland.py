"""Linked branch, leaf and ground-cover meshes in world metres."""

from math import cos, sin, tau
from random import Random

from biome import entrance_grade, habitat
from kit import add, mat, mesh
from mathutils import Vector


def plant(species, seed, detail):
    rng = Random(seed)
    vertices, faces, slots = [], [], []

    def face(*idx, tone):
        faces.append(idx)
        slots.append(tone)

    def branch(a, b, r, t):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        normal = d.orthogonal().normalized()
        axis = d.cross(normal)
        n = 6 if detail else 4
        k = len(vertices)
        for j in range(n):
            delta = cos(tau * j / n) * normal + sin(tau * j / n) * axis
            vertices.extend([a + r * delta, b + t * delta])
            u = k + j * 2
            v = k + ((j + 1) % n) * 2
            face(u, v, v + 1, u + 1, tone=0)

    def leaf(a, delta, width, tone, arch=0.13, rows=1):
        across = Vector((-delta.y, delta.x, 0)).normalized()
        up = Vector((0, 0, 1)) * delta.length
        k = len(vertices)
        for j in range(rows + 1):
            u = j / rows
            half = (
                width * (0.025 + sin(u**0.79 * 3.14159) ** 0.83)
                if rows > 1
                else width * (1 - 0.98 * u)
            )
            mid = a + delta * u + up * (arch * sin(3.14159 * u))
            # Fold and twist along the midrib to break the plane of each frond.
            across.z = 0.27 * sin(u * 5.1 + a.x * 7 + a.y * 3)
            vertices.extend(
                [
                    mid - half * across,
                    mid + Vector((0, 0, 0.21 * half)),
                    mid + half * across,
                ]
            )
            if j:
                v = k + j * 3
                face(v - 3, v, v + 1, v - 2, tone=tone)
                face(v - 2, v + 1, v + 2, v - 1, tone=tone)

    def radial(yaw):
        return Vector((cos(yaw), sin(yaw), 0))

    up = Vector((0, 0, 1))
    base = Vector((0, 0, -0.065))
    if species in ("fern", "arum", "tuft"):
        for i in range({"fern": 11, "arum": 8, "tuft": 32}[species]):
            a = 2.4 * i + rng.uniform(-0.35, 0.35)
            direction = radial(a)
            rise = rng.uniform(0.3, 0.78)
            end = rng.uniform(0.32, 0.77) * direction + rise * up
            tint = rng.randrange(1, 5)
            if species == "tuft":
                leaf(base, end * 0.73, 0.014, tint, 0.17, 4)
            if species == "arum":
                branch(base, end, 0.012, 0.005)
                leaf(
                    base + end, end * 0.61 - up * (rise * 0.82), 0.109, tint, 0.095, 14
                )
            if species == "fern":
                branch(base, end, 0.009, 0.002)
                for j in range(13):
                    u = 0.21 + j * 0.059
                    for side in (-1, 1):
                        v = radial(a + side * 1.04) * (0.032 + 0.14 * sin(u * 3.3))
                        leaf(base + end * u, v + 0.02 * up, 0.017, tint, 0.19, 3)
    else:
        # Multi-axis crown with uneven secondary forks. Leaves grow from
        # the same tip positions at all detail levels.
        trunk = Vector((rng.uniform(-0.13, 0.13), rng.uniform(-0.13, 0.13), 0.66))
        branch(base, trunk, 0.036, 0.012)
        for j in range(7):
            elbow = trunk * 0.073 + radial(j * 2.4) * 0.056
            branch(trunk * 0.19, elbow, 0.019, 0.014)
            branch(elbow, radial(j * 2.4) * 0.106 - up * 0.142, 0.015, 0.003)
        for j in range(10):
            a = j * 2.4
            p = trunk * (0.43 + j * 0.058)
            q = p + radial(a) * rng.uniform(0.08, 0.19) + up * rng.uniform(0.075, 0.22)
            branch(p, q, 0.014, 0.009)
            for m in range(4):
                r = (
                    q
                    + radial(a + (m - 1.5) * 0.91) * rng.uniform(0.055, 0.154)
                    + up * rng.uniform(0.08, 0.21)
                )
                branch(q, r, 0.009, 0.002)
                sprigs = Random(seed * 217 + j * 31 + m)
                for v in range(9 if detail else 5):
                    yaw = v * 2.4 + sprigs.uniform(-0.3, 0.3)
                    offset = radial(yaw) * sprigs.uniform(
                        0.071, 0.139
                    ) + up * sprigs.uniform(-0.088, 0.078)
                    branch(r, r + offset, 0.002, 0.0006)
                    for h in range(7 if detail else 5):
                        base = r + offset * (0.27 + 0.72 * h / 6)
                        delta = radial(
                            yaw + (-1 if h % 2 else 1) * 1.18
                        ) * sprigs.uniform(0.027, 0.069)
                        delta += up * sprigs.uniform(-0.063, 0.016)
                        leaf(
                            base,
                            delta,
                            0.015 if detail else 0.024,
                            sprigs.randrange(1, 5),
                            0.128,
                            2,
                        )
    obj = mesh(species, vertices, faces, mat("4d3d2a", grain=13, rough=0.94))
    for shade in ("162d28", "374d2b", "4f6633", "708644"):
        obj.data.materials.append(mat(shade, rough=0.63, grain=43))
    uv = obj.data.uv_layers.new(name="Leaf panels")
    for polygon, slot in zip(obj.data.polygons, slots, strict=True):
        for i, corner in enumerate(polygon.loop_indices):
            uv.data[corner].uv = ((0, 0), (1, 0), (1, 1), (0, 1))[i]
        polygon.material_index = slot
    return obj


def scatter(seed, full, vista):
    from karst_layout import elevation

    variants = {}
    rng = Random(seed + 127)

    def grow(kind, position, size, detail=False):
        variant = rng.randrange(7)
        token = (kind, variant, detail)
        if token in variants:
            item = add(kind, variants[token])
        else:
            item = plant(kind, seed + 36 + variant, detail)
            variants[token] = item.data
        item.location = position
        item.scale = (
            size,
            size * rng.uniform(0.76, 1.18),
            size * rng.uniform(0.86, 1.21),
        )
        item.rotation_euler.z = rng.uniform(0, tau)

    for i in range(1100 if full else 400):
        x = rng.uniform(-22, -0.37)
        y = rng.choice((-1, 1)) * rng.uniform(1.92, 8.8)
        z = entrance_grade(x, y, seed)
        slope = abs(entrance_grade(x, y + 0.1, seed) - z) * 10
        chance, kind = habitat(x, y, z, slope, seed)
        if rng.random() < chance:
            grow(
                kind,
                (x, y, z - 0.025),
                rng.uniform(0.42, 1.08) * min(1, (abs(y) - 1.48) / 1.7),
            )
    # Dense understory patches staggered beside the open lane.
    for _ in range(24 if full else 12):
        x, y = rng.uniform(-13, -1.2), rng.choice((-1, 1)) * rng.uniform(3.4, 5.8)
        for j in range(7):
            u, v = x + rng.uniform(-0.68, 0.68), y + rng.uniform(-0.54, 0.54)
            grow(
                "fern" if j < 4 else "tuft",
                (u, v, entrance_grade(u, v, seed) - 0.04),
                rng.uniform(0.5, 1.15),
            )
    for i in range(18):
        side = rng.choice((-1, 1))
        x, y = rng.uniform(-14, -1.5), side * rng.uniform(3.4, 6.1)
        z = entrance_grade(x, y, seed)
        grow("broadleaf", (x, y, z - 0.106), rng.uniform(0.89, 1.76))
    for i in range(375 if vista else 125):
        x = rng.uniform(-35, 10) if vista else rng.uniform(-19, -1)
        y = rng.choice((-1, 1)) * rng.uniform(6.4, 39 if vista else 12)
        z = entrance_grade(x, y, seed) if -22 < x < 0 and abs(y) < 11 else -2
        if vista:
            z = max(z, elevation(x, y, seed))
        if z < 1:
            continue
        chance, _ = habitat(x, y, z, 0.26, seed)
        if i < 20 or rng.random() < chance:
            # Use the higher LOD on near floor plants. Foliage at distance
            # shares the trunk, fork and roots with the denser variant.
            grow(
                "broadleaf",
                (x, y, z - 0.17),
                rng.uniform(4.7, 11),
                full and abs(y) < 12 and x < 0,
            )
