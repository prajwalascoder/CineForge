"""Linear wave components shared by the Blender mesh, waterline probes and white water.

World metres, +Z up, +X bow. The vessel is a graphic follower, not a naval model.
The functions up through attitude run without bpy for deterministic preflight checks.
"""

import math
import random
from math import cos, sin, tau


def spectrum(water, seed):
    rng = random.Random(seed)
    angle = math.radians(water["direction"])
    ux, uy = water["current"]
    for length, weight, turn in (
        (22, 0.47, 0),
        (13, 0.28, -0.64),
        (9, 0.13, 0.51),
        (5.8, 0.08, -0.35),
        (3.25, 0.04, 0.95),
    ):
        direction = angle + turn + rng.uniform(-0.12, 0.12)
        k = tau / length
        kx, ky = k * cos(direction), k * sin(direction)
        omega = math.sqrt(9.81 * k * math.tanh(k * water["depth"])) + kx * ux + ky * uy
        chop = 1 if length >= 9 else 0.5 + water["wind"] / 14
        yield kx, ky, omega, rng.uniform(0, tau), 0.5 * water["height"] * weight * chop


def height(bands, x, y, t):
    return sum(
        a * sin(kx * x + ky * y + phase - w * t) for kx, ky, w, phase, a in bands
    )


def attitude(bands, x, y, yaw, scale, t, response):
    # Paired longitudinal and transverse gauges filter waves shorter than the hull.
    c, s = cos(yaw), sin(yaw)

    def probe(dx, dy):
        return height(
            bands, x + scale * (dx * c - dy * s), y + scale * (dx * s + dy * c), t
        )

    fore, aft, port, starboard = (
        probe(3.6, 0),
        probe(-3.6, 0),
        probe(0, 1.1),
        probe(0, -1.1),
    )
    return (
        response * (fore + aft + port + starboard) / 4,
        response * math.atan2(port - starboard, 2.2 * scale),
        response * math.atan2(aft - fore, 7.2 * scale),
    )


def surface(s, evaluate, fps, length, proxy):
    import numpy as np
    from kit import box, key, mat, mesh, scene

    spec = s["simulation"]
    water = spec["ocean"]
    scene["swell_wind"] = water["wind"]
    bands = list(spectrum(water, s["seed"]))
    surface = mat(water["color"], 0.48, water["roughness"], 1.24)
    box("Offshore", (0, 0, -0.51 - water["height"] * 0.61), (14000, 14000, 1), surface)
    # Two editable spatial modes per wave. Time affects only their coefficients.
    n = 150 if proxy else 270
    d = np.linspace(-1, 1, n)
    axis = 26 * d + 40 * d**3
    x, y = np.meshgrid(axis, axis)
    xyz = np.stack([x.ravel(), y.ravel(), np.zeros(n * n)], axis=1).astype("f")
    faces = [(j, j + 1, j + n + 1, j + n) for j in range(n * (n - 1)) if j % n != n - 1]
    grid = mesh("Swell", xyz.tolist(), faces, surface, smooth=True)
    grid.shape_key_add(name="Mean sea level")
    kfs = []
    for i, (kx, ky, w, phase, a) in enumerate(bands):
        for fn in (np.sin, np.cos):
            block = grid.shape_key_add(
                name=f"Swell {i + 1} {fn.__name__}", from_mix=False
            )
            block.slider_min = -1
            xyz[:, 2] = a * fn(kx * xyz[:, 0] + ky * xyz[:, 1])
            block.data.foreach_set("co", xyz.ravel())
            kfs.append(block)
    anchor = next((o for o in s["objects"] if o["asset_id"] == "ship"), None)
    for f in range(length + 1):
        t = f / fps
        x, y = (
            evaluate(anchor["id"], "location", t, anchor["position"])[:2]
            if anchor
            else (0, 0)
        )
        grid.location = (x, y, 0)
        key(grid, f, "location")
        for i, (kx, ky, w, phase, _) in enumerate(bands):
            angle = phase - w * (spec["start"] + t) + x * kx + y * ky
            for block, value in zip(kfs[2 * i : 2 * i + 2], (cos(angle), sin(angle))):
                block.value = value
                key(block, f, "value")


def sail(root, obj, s, sample, fps, length, proxy):
    from kit import add, key, mat, mesh

    spec = s["simulation"]
    bands = list(spectrum(spec["ocean"], s["seed"]))
    scale = obj["scale"]
    yaw = obj["rotation"][2]
    poses = []
    for f in range(length + 1):
        u = f / fps
        t = spec["start"] + u
        x, y, _ = sample("location", u, obj["position"])
        low, high = max(0, u - 0.02), min(s["duration_seconds"], u + 0.02)
        delta = sample("location", high) - sample("location", low)
        speed = delta.length / max(0.0001, high - low)
        if speed > 0.001:
            yaw += (math.atan2(delta.y, delta.x) - yaw + math.pi) % tau - math.pi
        z, roll, pitch = attitude(bands, x, y, yaw, scale, t, obj["wave_response"])
        root.location = (x, y, z)
        root.rotation_euler = (roll, pitch, yaw)
        key(root, f, "location", "rotation_euler")
        root["hull_speed"] = float(speed)
        key(root, f, '["hull_speed"]')
        poses.append((t, x, y, yaw, speed))
    # Advect broken ribbons of foam from the shoulders and the propeller wash.
    # Small linked patches keep the editable wake light on memory.
    rng = random.Random(s["seed"] + 901)
    patch = mesh(
        "Foam",
        [(1, 0, 0), (0.18, 0.86, 0.07), (-1, 0.32, 0), (-0.45, -1, 0), (0.66, -0.5, 0)],
        [(0, 1, 2, 3, 4)],
        mat("b7dada", rough=0.84, glow=0.16),
    )
    count = 126 if proxy else 246
    for i in range(count):
        o = add("Breaking water", patch.data) if i else patch
        o["wake_patch"] = True
        side = 1 if i % 2 else -1
        wash = i % 3 == 0
        delay = rng.random()
        width = rng.uniform(0.045, 0.14)
        drift = rng.uniform(-0.35, 0.35)
        for f in range(length + 1):
            t, x, y, heading, speed = poses[min(f, length)]
            power = min(1.0, speed / 2.25)
            u = (delay + t * 0.22) % 1
            size = (
                scale * power * width * (math.sin(math.pi * u) ** 0.58)
                if 0.025 < u < 0.975
                else 0.0
            )
            dx = (-4.65 - 12 * u if wash else 4.6 - 14 * u) * scale
            dy = (
                side
                * (0.2 + u * 1.5 if wash else 0.59 + min(1, u * 5) * 0.74 + u * 1.65)
                + drift
            ) * scale
            px = x + dx * cos(heading) - dy * sin(heading)
            py = y + dx * sin(heading) + dy * cos(heading)
            o.location = (px, py, height(bands, px, py, t) + 0.034)
            o.rotation_euler.z = heading - side * 0.29
            o.scale = (size * 2.9, size, size)
            key(o, f, "location", "rotation_euler", "scale")
