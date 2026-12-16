"""Shared bank samples for district water, silt and vegetation exclusions."""

from math import cos, sin


def bank(kind, x, seed):
    phase = (seed % 1009) * 0.21
    noise = (
        sin(x * 0.47 + phase) * 0.34
        + cos(x * 0.17 - phase) * 0.79
        + sin(x * 0.89) * 0.08
    )
    if kind == "lake":
        edge = max(0, 1 - (x / 34) ** 2) ** 0.5
        return 15 + noise - 11 * edge, 15 + noise + 11 * edge
    near = 4 + noise + 1.6 * sin(0.11 * x + phase)
    return near, near + 7 + 2 * cos(x * 0.15) if kind == "river" else 310


def banks(kind, cx, back, seed, detail):
    width = 34 if kind == "lake" else 225
    n = (180 if kind == "lake" else 480) if detail else (70 if kind == "lake" else 190)
    # Two bank strips and rippled quads in the same coordinate frame.
    steps = 18 if detail else 6
    vertices = []
    faces = []
    for i in range(n + 1):
        x = width * (2 * i / n - 1)
        lo, hi = bank(kind, x, seed)
        for j in range(steps + 1):
            t = j / steps
            y = lo + (hi - lo) * t
            z = -0.044 + 0.017 * sin(4 * x + y) * sin(2.5 * y - x)
            vertices.append((cx + x, back + y, z))
            if j and i:
                k = len(vertices) - 1
                q = (k - steps - 2, k - 1, k, k - steps - 1)
                if kind == "lake" and i == 1:
                    q = q[:3]
                elif kind == "lake" and i == n:
                    q = (q[0], q[1], q[3])
                faces.append(q)
    return vertices, faces
