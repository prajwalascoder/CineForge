"""Bake heading from a sampled path. Explicit rotation tracks always win."""

from math import atan2, hypot, pi, sin

from kit import key, pivot


def clamp(v, magnitude):
    return max(-magnitude, min(magnitude, v))


def follow(root, sample, fps, length, asset, auto=True):
    # Keep the suspension local to the body. Wheel hubs remain on the road.
    body = None
    if asset in ("vehicle", "truck"):
        children = list(root.children)
        body = pivot("Sprung body", parent=root)
        for part in children:
            if not part.name.startswith("Axle"):
                part.parent = body
    yaw = root.rotation_euler.z
    speed = roll = 0
    distance = root.get("travel_m", 0)
    steering = (
        [a for a in root.children if a.name.startswith("Axle") and a.location.x > 0]
        if body
        else []
    )
    positions = [sample("location", f / fps) for f in range(length)]
    for f, pos in enumerate(positions):
        a, b = max(0, f - 2), min(length - 1, f + 2)
        v = (positions[b] - positions[a]) * (fps / max(1, b - a))
        horizontal = hypot(v.x, v.y)
        rate = 0
        if horizontal > 0.001:
            # Unwrap successive yaw angles across the +/- pi boundary.
            delta = (atan2(v.y, v.x) - yaw + pi) % (2 * pi) - pi
            yaw += delta
            rate = delta * fps if f else 0
            bank = (
                clamp(-atan2(horizontal * rate, 9.81), 0.52)
                if asset == "aircraft"
                else 0
            )
            roll += min(1, 5 / fps) * (bank - roll)
            pitch = -atan2(v.z, horizontal) if asset == "aircraft" else 0
            if auto:
                root.rotation_euler = (roll, pitch, yaw)
        if auto:
            key(root, f, "rotation_euler")
        if body:
            for hub in steering:
                hub.rotation_euler.z = clamp(
                    atan2(
                        rate * (4.09 if asset == "truck" else 2.88) * root.scale.x,
                        max(0.01, horizontal),
                    ),
                    0.56,
                )
                key(hub, f, "rotation_euler")
            if f:
                distance += (pos - positions[f - 1]).length
            accel = (horizontal - speed) * fps if f else 0
            body.rotation_euler.y = clamp(-0.003 * accel, 0.038)
            body.location.z = 0.008 * sin(distance * 1.12) * min(1, horizontal * 0.26)
            key(body, f, "location", "rotation_euler")
        speed = horizontal
