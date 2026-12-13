"""Sea-level water, a keyed displacement front and ballistic contact spray."""

import math
import random

import numpy as np
from kit import key, mat, mesh


def build(scene, entry, evaluate, fps, length, seed):
    # Editable ocean surface for the packed Blender scene. The native renderer
    # evaluates its own short-wave field on the same plane and simulation clock.
    water = mat("244051", 0.27, 0.16)
    plane = mesh(
        "River surface",
        [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)],
        [(0, 1, 2, 3)],
        water,
    )
    scene["analytic_surface"] = plane.name
    # Keep a kilometre-scale river visible in the editable Blender scene.
    plane.scale.x = plane.scale.y = 4
    ocean = plane.modifiers.new("Short wind waves", "OCEAN")
    ocean.spatial_size = 256
    ocean.repeat_x = ocean.repeat_y = 12
    ocean.resolution = 5
    ocean.viewport_resolution = 2
    ocean.wave_scale = 0.23
    ocean.wind_velocity = 4.3
    for f in (0, length - 1):
        ocean.time = f / fps
        key(ocean, f, "time")
    if not entry:
        return
    actor, onset, beam = entry["target"], entry["time"], entry["beam"]

    def location(t):
        return evaluate(actor, "location", t, (0, 0, 0))

    origin = location(onset)
    direction = location(onset + 0.1) - location(onset - 0.1)
    direction.z = 0
    direction.normalize()
    scene["water_source"] = actor
    scene["contact"] = [*origin[:2], *direction[:2], onset, beam]
    rng = random.Random(seed)
    # Sample the trajectory at emission. Each particle retains its world-space
    # launch velocity instead of sticking to the source as it decelerates.
    particles = []
    for i in range(5200):
        dt = rng.random() ** 1.45 * min(6.7, length / fps - onset)
        t = onset + dt
        p = location(t)
        v = (location(t + 0.025) - location(t - 0.025)) * 20
        speed = math.hypot(v.x, v.y)
        if speed < 2:
            continue
        side = 1 if i % 2 else -1
        a = rng.uniform(0.16, 1)
        h = min(13, speed * 0.26) * a
        along = rng.uniform(-1.4, 1.2) * beam
        width = side * beam * rng.choice((0.42, 0.5, 1.28))
        dx = direction.x * along - direction.y * width
        dy = direction.y * along + direction.x * width
        outward = side * speed * rng.uniform(0.045, 0.27)
        k = rng.uniform(0.19, 0.62)
        particles.append(
            (
                t,
                p.x + dx,
                p.y + dy,
                v.x * k - direction.y * outward,
                v.y * k + direction.x * outward,
                h,
                rng.uniform(0.018, 0.175),
            )
        )
    if not particles:
        return
    t, x, y, u, v, h, r = np.asarray(particles).T
    verts = np.zeros((len(t) * 4, 3), dtype=np.float32)
    faces = (
        np.array([[0, 1, 2], [2, 3, 0], [0, 3, 1], [1, 3, 2]])
        + 4 * np.arange(len(t))[:, None, None]
    )
    spray = mesh(
        "Spray",
        verts.tolist(),
        faces.reshape(-1, 3).tolist(),
        mat("d0e0eb", 0.02, 0.45),
    )
    scene["ballistic_spray"] = spray.name
    spray.shape_key_add(name="Rest")
    # Absolute shape keys allow deterministic seeking and frame recovery.
    keys = spray.data.shape_keys
    keys.use_relative = False
    start = max(0, int(onset * fps) - 1)
    stop = min(length - 1, math.ceil((max(t) + 3) * fps))
    for f in range(start, stop + 2, 2):
        dt = f / fps - t
        z = h * dt - 4.905 * dt**2
        active = (dt >= 0) & (z > 0)
        size = np.where(active, r * np.minimum(1, z * 3), 0)
        loc = np.stack((x + u * dt, y + v * dt, np.maximum(z, -1)), axis=1)
        loc[~active, 2] = -1
        coordinates = loc[:, None, :] + size[:, None, None] * np.array(
            [[1, 0, -1], [-1, 0, -1], [0, 1, 1], [0, -1, 1]]
        )
        block = spray.shape_key_add(name=f"Spray {f}", from_mix=False)
        block.interpolation = "KEY_LINEAR"
        block.data.foreach_set("co", coordinates.astype(np.float32).ravel())
        keys.eval_time = block.frame
        key(keys, f, "eval_time")
    keys.eval_time = 0
    key(keys, start - 1, "eval_time")
