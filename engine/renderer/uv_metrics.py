"""Area-weighted UV diagnostics on source geometry, independent of Blender."""

from dataclasses import dataclass

import numpy as np

BATCH = 65536
MAX_ANISOTROPY = 8.0
MAX_AREA_FACTOR = 16.0
MIN_COVERAGE = 0.05


@dataclass(frozen=True)
class UVReport:
    triangles: int
    degenerate: int
    invalid_surface: int
    max_anisotropy: float
    stretched_fraction: float
    max_area_factor: float
    uneven_fraction: float

    def issue(self, name, *, distortion=True):
        defects = []
        if self.degenerate:
            defects.append(
                f"collapsed or non-finite UVs on {self.degenerate} of {self.triangles} triangles"
            )
        if self.invalid_surface:
            defects.append(
                f"invalid surface area on {self.invalid_surface} of {self.triangles} triangles"
            )
        if distortion and self.stretched_fraction >= MIN_COVERAGE:
            defects.append(
                f"{self.stretched_fraction:.1%} of surface exceeds {MAX_ANISOTROPY:g}x "
                f"anisotropy (peak {self.max_anisotropy:.3g}x)"
            )
        if distortion and self.uneven_fraction >= MIN_COVERAGE:
            defects.append(
                f"{self.uneven_fraction:.1%} of surface exceeds {MAX_AREA_FACTOR:g}x "
                f"UV area variation (peak {self.max_area_factor:.3g}x)"
            )
        if defects:
            return f"UV inspection of {name} found " + ", ".join(defects)
        return None


def measure_uv(positions, uv, vertices, loops, slots, transform):
    """Compare the UV Jacobian to each transformed triangle's tangent plane.

    The two principal stretches s1 >= s2 satisfy
    det = s1*s2 = |UV cross| / |position cross|
    and (s1² + s2²) / det = k + 1/k, where k = s1/s2.
    This avoids per-triangle decompositions and remains valid for mirrored charts.
    """
    n = len(vertices)
    weights = np.zeros(n)
    log_area = np.zeros(n)
    transform = np.asarray(transform, dtype=np.float64)
    if not np.isfinite(transform).all():
        raise ValueError("Invalid mesh transform")
    stretched = peak = 0.0
    degenerate = unusable = 0
    for start in range(0, n, BATCH):
        part = slice(start, start + BATCH)
        p = np.asarray(positions[vertices[part]], dtype=np.float64)
        t = np.asarray(uv[loops[part]], dtype=np.float64)
        with np.errstate(invalid="ignore", over="ignore"):
            a = (p[:, 1] - p[:, 0]) @ transform.T
            b = (p[:, 2] - p[:, 0]) @ transform.T
            u = t[:, 1] - t[:, 0]
            v = t[:, 2] - t[:, 0]
            area = np.linalg.norm(np.cross(a, b), axis=1)
            mapped = np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0])
        good_uv = np.isfinite(mapped) & (mapped >= 1e-12)
        good_xyz = np.isfinite(area) & (area > 0)
        degenerate += int((~good_uv).sum())
        unusable += int((~good_xyz).sum())
        keep = good_uv & good_xyz
        if not keep.any():
            continue
        a, b, u, v, area, mapped = (arr[keep] for arr in (a, b, u, v, area, mapped))
        weights[part][keep] = area
        log_area[part][keep] = np.log2(mapped) - np.log2(area)
        gradients = sum(
            np.sum((u[:, i, None] * b - v[:, i, None] * a) ** 2, axis=1) for i in (0, 1)
        )
        half = np.maximum(1.0, gradients / (2 * area * mapped))
        k = half + np.sqrt(half - 1) * np.sqrt(half + 1)
        peak = max(peak, float(k.max()))
        stretched += float(area[k > MAX_ANISOTROPY].sum())

    # Compare density within a material slot. Area weighting keeps a tiny
    # tessellated detail from dominating the reference scale of an entire mesh.
    total = float(weights.sum())
    factor = uneven = 0.0
    if total:
        sums = np.bincount(slots, weights=weights)
        centers = np.bincount(slots, weights=weights * log_area)
        np.divide(centers, sums, out=centers, where=sums > 0)
        delta = np.abs(log_area - centers[slots])
        delta[weights == 0] = 0
        factor = float(np.exp2(delta.max()))
        uneven = float(weights[delta > np.log2(MAX_AREA_FACTOR)].sum()) / total
    return UVReport(
        n,
        degenerate,
        unusable,
        peak,
        stretched / total if total else 0.0,
        factor,
        uneven,
    )
