"""Metric sole sampling for a fixed support surface in performer space."""

from math import cos, hypot, isfinite, sin
from typing import NamedTuple


class Support(NamedTuple):
    z: float
    normal: tuple[float, float, float]
    unevenness: float


def contact(sample, x, y, heading, *, half_width=0.063, toe=0.234, heel=0.06):
    """Fit a support plane under the sole and bias it up to clear the five samples."""
    c, s = cos(heading), sin(heading)

    def height(i, j):
        value = sample(x + i * c - j * s, y + i * s + j * c)
        if value is None or not isfinite(value):
            raise ValueError(
                "Missing ground under a contact. Move the performer onto the walking surface."
            )
        return value

    points = [
        (i, j, height(i, j)) for i in (-half_width, half_width) for j in (-toe, heel)
    ]
    a, b, d, e = (v[2] for v in points)
    dx = ((d - a) + (e - b)) / (4 * half_width)
    dy = ((b - a) + (e - d)) / (2 * (toe + heel))
    if hypot(dx, dy) > 0.34:
        raise ValueError("Slope exceeds the supported walking grade. Replan footfalls.")
    residuals = [z - i * dx - j * dy for i, j, z in points] + [height(0, 0)]
    error = max(residuals) - min(residuals)
    if error > 0.012:
        raise ValueError("Footprint crosses a step or uneven ground. Replan footfalls.")
    norm = hypot(dx, dy, 1)
    # Move the ankle up by the extra height required by the tilted foot.
    z = max(residuals) + 0.083 * (norm - 1)
    if max(abs(z), abs(dx), abs(dy)) < 1e-5:
        return Support(0.0, (0.0, 0.0, 1.0), 0.0)
    return Support(
        z, ((s * dy - c * dx) / norm, (-s * dx - c * dy) / norm, 1 / norm), error
    )


def static_grade(root, floor):
    """The animator and the terrain share a single transform and metre scale."""
    from mathutils.bvhtree import BVHTree

    transform = root.matrix_basis.inverted() @ floor.matrix_basis
    vertices = [transform @ v.co for v in floor.data.vertices]
    triangles = [tuple(f.vertices) for f in floor.data.polygons]
    tree = BVHTree.FromPolygons(vertices, triangles)

    def height(x, y):
        point = tree.ray_cast((x, y, 0.65), (0, 0, -1), 1.3)[0]
        return None if point is None else float(point.z)

    return height
