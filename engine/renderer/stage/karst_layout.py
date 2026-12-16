"""Shared metre-space constraints for an invented limestone passage, not survey data."""

from itertools import pairwise
from math import copysign, cos, sin, tau

# Station, lateral centre, half-width, floor, ceiling. The roof dips below
# the flood line in the squeeze before the second air bell.
SECTIONS = (
    (0, 0, 4.4, 1.65, 7.3),
    (3, 0.2, 3.9, -0.1, 5.7),
    (6, 0.35, 5.2, -0.2, 6.3),
    (10, 0, 4.1, -0.1, 4.6),
    (12.2, 0, 1.8, -0.3, 2.5),
    (15.8, 0, 1.3, -0.35, 1.24),
    (18, 0.2, 1.5, -0.4, 1.08),
    (21, 0.75, 4.4, -0.2, 5.4),
    (25, 0.4, 3.2, 0.25, 4.8),
    (28, 0, 1.7, 1.8, 3.8),
)


def travel(u, level):
    """Swimmer's torso centre. The fixed guide and hand contact use this grade."""
    return 5 + 10.5 * u, 0, level - 0.11 - (level - 0.82) * u


def guide(x, level):
    return x, -0.395, travel((x - 5) / 10.5, level)[2] - 0.17


def section(x, stations=SECTIONS):
    for a, b in pairwise(stations):
        if a[0] <= x <= b[0]:
            f = (x - a[0]) / (b[0] - a[0])
            u = f * f * (3 - 2 * f)
            return tuple(
                lo + u * (hi - lo) for lo, hi in zip(a[1:], b[1:], strict=True)
            )
    raise ValueError("Station outside the connected passage")


def point(x, angle, phase, stations=SECTIONS):
    """Bounded superellipse erosion. Octaves are continuous across section seams."""
    centre, width, bed, roof = section(x, stations)
    c, s = cos(angle), sin(angle)
    f = angle + phase
    scale = (
        1
        + 0.072 * sin(4 * f + x * 0.8)
        + 0.039 * sin(9 * angle + 1.7 * x)
        + 0.034 * cos(15 * angle + 0.7 * x + phase)
        + 0.018 * sin(26 * angle - 4.3 * x)
        + 0.009 * sin(37 * angle + 9.1 * x)
    )
    # Fluted bedding and low solution notches follow the walls. Bound these
    # perturbations to preserve passage clearance around the narrowest sump.
    band = (bed + roof + (roof - bed) * c) * 0.5
    notch = abs(sin(3.8 * band + 0.38 * x + 0.23 * sin(5 * angle)))
    scale += (
        0.038 * notch**0.36 - 0.009 + 0.018 * sin(14 * x + 5 * angle) * sin(33 * angle)
    )
    y = centre + width * copysign(abs(s) ** 0.8, s) * scale
    z = (bed + roof + (roof - bed) * copysign(abs(c) ** 0.79, c) * scale) / 2
    return x, y, z


def shell(seed, rings, sides, stations=SECTIONS):
    """Cross-section sweep with inward winding and contiguous indexed seams."""
    phase = (seed % 360) * tau / 360
    verts, faces = [], []
    for i in range(rings + 1):
        x = stations[0][0] + (stations[-1][0] - stations[0][0]) * i / rings
        for j in range(sides):
            verts.append(point(x, tau * j / sides, phase, stations))
            if i:
                a = (i - 1) * sides + j
                b = (i - 1) * sides + (j + 1) % sides
                faces.append((a, b, b + sides, a + sides))
    return verts, faces


def elevation(x, y, seed):
    """Valley and overlapping strike ridges. Preserve the passage and the launch apron."""
    from math import exp

    if __package__:
        from .biome import field
    else:
        from biome import field

    a = (seed % 127) * 0.019
    bend = 4 * sin(0.062 * x) * min(1, max(0, (-x - 18) / 19))
    dist = abs(y - bend)
    shoulder = max(0, min(1, (dist - 4.1) / 20))
    ground = 1.43 + 0.14 * sin(0.19 * x + 0.24 * y) + 0.09 * cos(0.45 * x - 0.71 * y)
    if 0 <= x <= 28 and dist < 7:
        return -1.2
    rough = (
        0.69 * sin(0.23 * x + 0.57 * y + a)
        + 0.5 * cos(0.94 * x - 0.33 * y)
        + 0.3 * sin(1.5 * x + 0.78 * y)
    )
    foothill = (
        7.1
        + 3 * cos(0.096 * y + 0.22 * x + a)
        + 1.8 * sin(0.32 * y - 0.077 * x)
        + rough
    ) * shoulder
    foothill += (
        exp(-(((x - 4) / 14) ** 2))
        * min(1, max(0, (dist - 6) / 9))
        * (9.8 + 2.2 * sin(y * 0.35))
    )
    ridge = 0
    for centre, span, crest, phase in (
        (48, 24, 36, 1.7),
        (132, 54, 62, 0.29),
        (325, 86, 114, 3),
    ):
        u = y / span + phase + a
        fold = centre + span * (0.24 * sin(0.89 * u) + 0.09 * cos(2.8 * u))
        cut = (x - fold) / span
        flank = exp(-1.86 * abs(cut) ** 2.7)
        height = 0.79 + 0.32 * sin(1.45 * u) + 0.13 * cos(3.7 * u) + 0.03 * cos(9 * u)
        ridge += flank * (height * crest + rough + 2.2 * sin(0.38 * y - 0.14 * x))
    # Dissect the long strike ridges with branching gullies. The same field
    # is sampled on both sides of every tile so segmentation cannot open seams.
    drainage = abs(field(0.035 * x, 0.024 * y, seed))
    ridge *= (
        1
        + 0.068 * field(0.018 * x, 0.031 * y, seed + 9)
        - 0.12 * max(0, 1 - drainage**2 * 1.64) ** 2
    )
    if -30 < x < 0 and abs(y) < 10.5:
        return 1.12
    # Protect the inner bore through the final air bell.
    return ground + foothill + ridge * max(0, min(1, max(x - 27, dist - 7) / 9))


def terrain_tiles(seed, subdivisions):
    """Share samples along tile edges despite decreasing tessellation at distance."""
    knots = (-512, -224, -96, -48, 0, 48, 96, 224, 512)
    for i, (x0, x1) in enumerate(pairwise(knots)):
        if x1 <= -96:
            continue
        for j, (y0, y1) in enumerate(pairwise(knots)):
            if min(abs(y0), abs(y1)) > max(112, x1 + 64):
                continue
            vertices, quads = [], []
            n = subdivisions
            for a in range(n + 1):
                x = x0 + (x1 - x0) * a / n
                for b in range(n + 1):
                    y = y0 + (y1 - y0) * b / n
                    vertices.append((x, y, elevation(x, y, seed)))
                    if a and b:
                        k = len(vertices) - 1
                        quads.append((k - n - 2, k - 1, k, k - n - 1))
            yield (i, j), vertices, quads
