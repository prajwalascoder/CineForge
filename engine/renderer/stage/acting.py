"""Footfall-time root trajectory and contact-space arm constraints in metres."""

from math import cos, pi, sin, sqrt

from kit import amber, beam, box, glass, key, mat, navy, pivot, sat, smooth, steel
from mathutils import Vector


def stride(feet, distance, u, gait):
    # Footfalls are evenly spaced in distance. Integrate a speed trapezoid
    # to ease into and out of the walk while leaving steady strides in between.
    count = max(
        2,
        round(distance / {"deliberate": 0.447, "normal": 0.526, "brisk": 0.58}[gait])
        + 1,
    )
    ramp = min(0.24, 0.87 / count)
    a = min(u, 1 - u)
    q = (a * a / (2 * ramp) if a < ramp else a - ramp / 2) / (1 - ramp)
    clock = count * (q if u < 0.5 else 1 - q)
    step = distance / (count - 1)
    t = min(clock, count - clock)
    d = (t * t * 0.5 if t < 1 else t - 0.5) * step
    root = d if clock < count / 2 else distance - d
    pitch = {}
    for side in (-1, 1):
        parity = int(side > 0)
        i = ((int(clock) - parity) // 2) * 2 + parity
        previous = max(0, i - 1) * step
        following = min(distance, (i + 1) * step)
        phase = sat((clock - i - 0.045) / 0.91)
        swing = sin(pi * phase)
        feet[side].x += previous + (following - previous) * smooth(phase) - root
        feet[side].z += 0.095 * swing**1.45
        pitch[side] = 0.32 * swing * sin(2 * pi * phase)
    return root, pi * clock, pitch


def handle(t, evaluate):
    a = 1.52 * evaluate("set", "door", t, (0, 0, 0))[0]
    return Vector(
        (
            -3 - 0.122 * cos(a) + 1.024 * sin(a),
            -0.054 - 0.122 * sin(a) - 1.024 * cos(a),
            1.185,
        )
    )


def hinge(evaluate, fps, length, wood):
    panel = pivot("Hinged door", (-3, -0.054, 0))
    box("Door slab", (0, -0.654, 1.145), (0.067, 1.307, 2.29), wood, panel, 0.009)
    for side in (-1, 1):
        box("Beading", (side * 0.036, -0.65, 1.696), (0.018, 1.05, 0.821), navy, panel)
        box(
            "Vision panel",
            (side * 0.048, -0.65, 1.692),
            (0.01, 0.988, 0.763),
            glass,
            panel,
        )
        for j in range(8):
            box(
                "Privacy etching",
                (side * 0.056, -0.65, 1.37 + j * 0.09),
                (0.002, 0.986, 0.01),
                steel,
                panel,
            )
    for z in (0.26, 1.18, 2.05):
        beam("Pivot", (0, 0, z - 0.07), (0, 0, z + 0.07), 0.022, steel, panel)
    box("Escutcheon", (-0.052, -1.102, 1.155), (0.042, 0.11, 0.24), navy, panel, 0.01)
    beam(
        "Spindle", (-0.028, -1.102, 1.185), (-0.122, -1.102, 1.185), 0.026, steel, panel
    )
    beam(
        "Handle",
        (-0.122, -1.124, 1.185),
        (-0.122, -0.927, 1.185),
        0.024,
        mat("ba925f", 0.7, 0.28),
        panel,
    )
    pivot("Handle contact", (-0.122, -1.024, 1.185), panel)
    box("Transom", (0, -0.65, 2.258), (0.104, 1.19, 0.018), amber, panel)
    for f in range(length):
        panel.rotation_euler.z = 1.52 * evaluate("set", "door", f / fps, (0, 0, 0))[0]
        key(panel, f, "rotation_euler")


def touch(t, contact, evaluate):
    if contact == "handle":
        return handle(t, evaluate)
    if contact == "document":
        return Vector((0.786, -0.179, 0.855))
    if contact == "mouse":
        return Vector((0.775, -0.323, 0.849))
    if contact == "keyboard":
        return Vector((0.811, -0.15, 0.85 - 0.009 * sin(t * 13) ** 4))
    return Vector(contact)


def solve_arm(shoulder, goal, weight, elbow, wrist, lower):
    # Blend the target and elbow pole, then solve the actual unequal bones.
    hand = Vector((1, 0, -0.063)).normalized()
    tip = goal - hand * 0.112
    mid = wrist.lerp(tip, weight)
    mid.z += 0.132 * sin(pi * weight)
    axis_to = (mid - shoulder).normalized()
    length = max(0.06, min(0.597, (mid - shoulder).length))
    wrist = shoulder + axis_to * length
    along = (0.319**2 - 0.279**2 + length**2) / (2 * length)
    pole = (elbow - shoulder).lerp(Vector((-0.15, -0.19, -0.6)), weight)
    projected = (pole - axis_to * axis_to.dot(pole)).normalized()
    elbow = shoulder + axis_to * along + projected * sqrt(max(0, 0.319**2 - along**2))
    down = Vector((0, 0, -1))

    def rot(v):
        return down.rotation_difference(v.normalized()).to_matrix().to_4x4()

    return (
        elbow,
        wrist,
        rot(elbow - shoulder),
        rot(wrist - elbow),
        lower.to_quaternion()
        .slerp(rot(hand).to_quaternion(), weight)
        .to_matrix()
        .to_4x4(),
    )


def attach(roots, objects, scene, length):
    from mathutils import Euler

    for obj in objects:
        grip = obj.get("grip")
        if not grip:
            continue
        prop = roots[obj["id"]]
        rig = next(
            o for o in roots[grip["actor"]].children_recursive if o.type == "ARMATURE"
        )
        hand = rig.pose.bones["Hand." + grip["hand"]]
        offset = Vector(grip["offset"])
        # Offset is expressed in anatomical rest axes relative to the wrist.
        rest = hand.bone.matrix_local.to_3x3().inverted()
        prop.rotation_mode = "QUATERNION"
        previous = None
        for f in range(length):
            scene.frame_set(f)
            world = rig.matrix_world @ hand.matrix
            basis = world.to_3x3() @ rest
            prop.location = world.translation + basis @ offset
            rot = (basis @ Euler(grip["rotation"]).to_matrix()).to_quaternion()
            if previous and previous.dot(rot) < 0:
                rot.negate()
            previous = rot
            prop.rotation_quaternion = rot
            key(prop, f, "location", "rotation_quaternion")
