"""Distance-locked paths for jogs and straight flights on the Atlas test stage."""

from math import cos, pi, sin

from kit import box, copper, mat, pivot, sat, smooth


def jogging(feet, meters, u):
    # Shorter stance period than walking. The two flight windows overlap at
    # toe-off. Ramp distance using a continuous cosine velocity profile.
    count = max(4, round(meters / 0.686) + 1)
    ramp = 0.15
    t = min(u, 1 - u)
    clock = (
        t - ramp * 0.5 if t > ramp else 0.5 * (t - ramp * sin(pi * t / ramp) / pi)
    ) / (1 - ramp)
    clock = count * (clock if u < 0.5 else 1 - clock)
    step = meters / (count - 1)
    d = min(clock, count - clock)
    x = (d * d / 2 if d < 1 else d - 0.5) * step
    root = x if clock <= count / 2 else meters - x
    ankle = {}
    for side in (-1, 1):
        parity = int(side > 0)
        i = ((int(clock + 0.17) - parity) // 2) * 2 + parity
        a = max(i - 1, 0) * step
        b = min(max(i + 1, 0) * step, meters)
        lo = max(0, i - 0.17)
        hi = min(count, i + 1.17)
        f = sat((clock - lo) / max(hi - lo, 1e-6))
        if a == b:
            f = 0
        feet[side].x += a + (b - a) * smooth(f) - root
        swing = sin(pi * f) ** 1.28
        feet[side].z += 0.213 * swing * (1 + 0.42 * cos(pi * f))
        ankle[side] = swing * (0.49 * cos(pi * f) + 0.21)
    return root, clock * pi, ankle


def stairs(origin, scale, down):
    flight = pivot("Practice flight", origin)
    flight.scale = (scale,) * 3
    tread = mat("4d6070", 0, 0.8, 28)
    for i in range(5):
        top = (4 - i if down else i) * 0.164
        if not top:
            continue
        x = 0.40 * i + 0.055
        box("Riser", (x, 0, top * 0.5), (0.4, 1.4, top), tread, flight, 0.005)
        box(
            "Nosing",
            (x + (-0.178 if not down else 0.178), 0, top),
            (0.027, 1.38, 0.001),
            copper,
            flight,
        )


def climb(feet, u, down):
    """Plant one shoe while the other clears the step before advancing."""
    ticks = 5 * (u - 0.55 * sin(2 * pi * u) / (2 * pi))
    k = min(4, int(ticks))
    f = ticks - k
    level = lambda j: 0.164 * (4 - j if down else j)
    locations = []
    for side in (-1, 1):
        i = k if (k % 2 == int(side > 0)) else k - 1
        phase = f if i == k else 1
        first, last = max(0, i - 1), min(4, i + 1)
        rise = smooth((phase - 0.65) / 0.35) if down else smooth(phase / 0.35)
        travel = smooth((phase if down else phase - 0.26) / 0.74)
        x = 0.40 * (first + (last - first) * travel)
        z = (
            level(first)
            + (level(last) - level(first)) * rise
            + 0.074 * sin(pi * phase) ** 2
        )
        locations.append((side, x, z))
    # Pelvis moves over the planted foot at mid swing.
    v = min(ticks, 5 - ticks)
    path = v * v / 2 if v < 1 else v - 0.5
    if ticks > 2.5:
        path = 4 - path
    root = 0.40 * path
    height = level(path)
    for side, x, z in locations:
        feet[side].x += x - root
        feet[side].z += z - height
    return root, height, ticks * pi
