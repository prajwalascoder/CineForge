"""Seeded terrain masks shared by preview, final detail and diagnostics."""

from math import cos, floor, sin


def noise(x, y, seed):
    """Continuous non-tiled value field with a deterministic integer hash."""
    i, j = floor(x), floor(y)
    u, v = x - i, y - j
    u *= u * (3 - 2 * u)
    v *= v * (3 - 2 * v)

    def sample(dx, dy):
        h = (
            (i + dx) * 1597334677 ^ (j + dy) * 3812015801 ^ seed * 3029495737
        ) & 0xFFFFFFFF
        h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
        return ((h ^ (h >> 13)) & 65535) / 32767.5 - 1

    return (sample(0, 0) * (1 - u) + sample(1, 0) * u) * (1 - v) + (
        sample(0, 1) * (1 - u) + sample(1, 1) * u
    ) * v


def field(x, y, seed):
    return (
        noise(x, y, seed)
        + 0.46 * noise(2.1 * x - 0.79 * y, 2.1 * y + 0.79 * x, seed + 1)
        + 0.2 * noise(5 * y, 5 * x, seed + 2)
    )


def entrance_grade(x, y, seed):
    # A stable traversable centre, then a broken sediment margin and raised banks.
    edge = min(1, max(0, (abs(y) - 1.45) / 2))
    z = 1.52 + edge * (
        0.16 * field(x * 0.6, y * 0.6, seed)
        + 0.08 * noise(x * 1.3, y * 2, seed + 11)
        + 0.134
    )
    return z + max(0, abs(y) - 4) * (0.55 + 0.24 * sin(x * 0.7) + 0.12 * cos(y * 0.8))


def habitat(x, y, z, slope, seed, biome="monsoon"):
    """A bounded scatter probability and a plant growth form, not a species census."""
    if slope > 1.55 or z > 180 or z < 0.5:
        return 0, None
    soil = noise(x * 0.33, y * 0.33, seed + 841)
    moisture = field(x * 0.12, y * 0.12, seed + 243) - 0.003 * z
    mass = noise(x * 0.67, y * 0.67, seed + 155)
    chance = max(
        0, min(0.98, 0.67 + 0.34 * soil + 0.24 * moisture + 0.45 * mass - 0.39 * slope)
    )
    if biome == "temperate":
        kind = "deciduous" if moisture > 0 else "pine"
    elif slope > 0.82:
        kind = "tuft"
    else:
        kind = "fern" if moisture > 0.18 else "arum" if soil > 0.23 else "tuft"
    return chance, kind
