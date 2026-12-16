"""Atlas wardrobe, secondary joints and hand constraints in metres, +X forward."""

from math import cos, pi, sin, sqrt

import bpy
from kit import (
    box,
    copper,
    dark,
    inscription,
    ivory,
    key,
    loft,
    mat,
    mesh,
    navy,
    pivot,
    sat,
    smooth,
    teal,
)
from mathutils import Matrix, Vector

SIDES = ((1, ".L"), (-1, ".R"))
DIGITS = ("Little", "Ring", "Middle", "Index", "Thumb")


def rot(axis, angle):
    return Matrix.Rotation(angle, 4, axis)


def chain(base):
    bones = {"Root": ((0, 0, 0), (0.16, 0, 0), None)}
    for name, (a, b, parent) in base.items():
        if name == "Pelvis":
            parent = "Root"
        if name == "Head":
            bones["Neck"] = (a, (0, 0, 1.57), "Spine")
            a, parent = (0, 0, 1.57), "Neck"
        if name.startswith("Arm"):
            parent = "Shoulder" + name[-2:]
            bones[parent] = ((0, 0, 1.45), a, "Spine")
        bones[name] = (a, b, parent)
    for side, tag in SIDES:
        y = base["Hand" + tag][0][1]
        bones["Toe" + tag] = (
            (0.15, side * 0.097, 0.035),
            (0.21, side * 0.097, 0.035),
            "Foot" + tag,
        )
        for i, k in enumerate(DIGITS):
            x = -0.031 + 0.0205 * i if i < 4 else 0.042
            z = 0.749 if i < 4 else 0.798
            length = (0.067, 0.08, 0.088, 0.08, 0.066)[i]
            for part in range(2):
                digit = k + str(part + 1) + tag
                bones[digit] = (
                    (x, y, z),
                    (x, y, z - length / 2),
                    "Hand" + tag if part == 0 else k + "1" + tag,
                )
                z -= length / 2
        for target, bone in [("Sole", "Foot"), ("Palm", "Hand")]:
            a = Vector(base[bone + tag][0])
            bones["IK." + target + tag] = (a, a + Vector((0.048, 0, 0)), "Root")
    return bones


def hand(bind, root, bones, tag, side, y, skin):
    palm = loft(
        "Thenar",
        [
            (z, rx, ry, 0, y)
            for z, rx, ry in [
                (0.734, 0.031, 0.012),
                (0.745, 0.041, 0.019),
                (0.767, 0.045, 0.021),
                (0.793, 0.042, 0.026),
                (0.82, 0.034, 0.023),
                (0.853, 0.031, 0.023),
            ]
        ],
        skin,
        root,
        20,
    )
    bind(palm, "Hand" + tag)
    for i, name in enumerate(DIGITS):
        a = Vector(bones[name + "1" + tag][0])
        b = Vector(bones[name + "2" + tag][0])
        tip = Vector(bones[name + "2" + tag][1])
        r = (0.009, 0.0099, 0.0102, 0.0101, 0.013)[i]
        digit = loft(
            name + " phalanges",
            [
                (z, r * w, r * w * 1.08, a.x, y)
                for z, w in [
                    (tip.z, 0.22),
                    (tip.z + 0.003, 0.72),
                    (tip.z + 0.008, 0.88),
                    (b.z - 0.006, 0.91),
                    (b.z, 1.01),
                    (b.z + 0.007, 0.95),
                    (a.z, 1.09),
                    (a.z + 0.009, 0.88),
                ]
            ],
            skin,
            root,
            12,
        )
        bind(digit, name + "1" + tag, name + "2" + tag, b.z, 0.014)


def styling(root, rig, bind, idn, width):
    cfg = idn["persona"]
    rig["identity"] = idn["id"]
    rig["identity_version"] = cfg["version"]
    rig["pattern"] = cfg["collection"]
    rig["skeleton"] = cfg["skeleton"]
    if cfg["hair"] != "none" and not (idn["hat"] or idn["helmet"]):
        shade = mat(
            "8a8580" if cfg["age"] == "older adult" else cfg["hair_color"], 0, 0.76, 80
        )
        # Sweep the hairline from the high temples to the nape.
        verts = []
        faces = []
        for j in range(13):
            for i in range(48):
                a = 2 * pi * i / 48
                phi = 0.03 + (1.79 - 0.71 * cos(a) + 0.09 * sin(3 * a)) * j / 12
                r = sin(phi) * (1 + 0.014 * sin(a * 17 + phi * 4))
                verts.append(
                    (
                        -0.011 + 0.119 * r * cos(a),
                        0.099 * r * sin(a),
                        1.683 + 0.137 * cos(phi),
                    )
                )
                k = len(verts) - 1
                if j:
                    h = k + 1 if i < 47 else k - 47
                    faces.append((k - 48, k, h, h - 48))
        bind(mesh("Swept hair", verts, faces, shade, parent=root, smooth=True), "Head")
        if cfg["hair"] == "bun":
            bind(
                loft(
                    "Chignon",
                    [
                        (z, r, r * 1.11, -0.126, 0)
                        for z, r in [
                            (1.57, 0.015),
                            (1.581, 0.036),
                            (1.609, 0.049),
                            (1.64, 0.046),
                            (1.657, 0.035),
                            (1.67, 0.012),
                        ]
                    ],
                    shade,
                    root,
                ),
                "Head",
            )
    uniform = cfg["collection"]
    if uniform in ("business", "formal", "aviation"):
        for side, _ in SIDES:
            v = [
                (0.158, 0, 1.235),
                (0.151, 0.118 * side * width, 1.405),
                (0.127, 0.089 * side * width, 1.414),
                (0.139, 0.128 * side * width, 1.434),
                (0.063, 0.081 * side, 1.512),
                (0.14, 0.038 * side, 1.472),
            ]
            lapel = mesh(
                "Notched lapel",
                v,
                [(0, 1, 2, 5), (2, 3, 4, 5)],
                mat("182737", 0, 0.69, 58),
                parent=root,
            )
            lapel.modifiers.new("Twill", "SOLIDIFY").thickness = 0.004
            bind(lapel, "Spine")
        bind(
            mesh(
                "Cotton inset",
                [
                    (0.156, 0, 1.25),
                    (0.152, 0.061, 1.416),
                    (0.116, 0.044, 1.49),
                    (0.116, -0.044, 1.49),
                    (0.152, -0.061, 1.416),
                ],
                [(0, 1, 4), (1, 2, 3, 4)],
                ivory,
                parent=root,
            ),
            "Spine",
        )
    if uniform in ("rescue", "industrial", "medical", "casual"):
        for side, tag in SIDES:
            y = side * 0.214 * width
            for z in (1.20, 1.252) if uniform in ("rescue", "industrial") else (1.25,):
                bind(
                    loft(
                        "Piping",
                        [(z, 0.076, 0.071, 0, y), (z + 0.023, 0.076, 0.072, 0, y)],
                        teal if uniform == "medical" else ivory,
                        root,
                    ),
                    "Arm" + tag,
                )
    if "earrings" in cfg["accessories"]:
        for side, _ in SIDES:
            bind(
                loft(
                    "Stud",
                    [
                        (1.631, 0.003, 0.003, -0.01, 0.084 * side),
                        (1.64, 0.009, 0.009, -0.01, 0.084 * side),
                        (1.649, 0.003, 0.003, -0.01, 0.084 * side),
                    ],
                    copper,
                    root,
                    14,
                ),
                "Head",
            )


def folder():
    # Give the file its own desk space. Retain a keyboard behind it.
    for o in bpy.context.scene.objects:
        if o.name.startswith(("Keyboard", "Keys", "Key cap")):
            o.location.x += 0.215
    paper = pivot("File 07")
    stock = mat("f1e7cb", 0, 0.81)
    box(
        "Linen cover",
        (0.087, 0, 0),
        (0.288, 0.218, 0.007),
        mat("9a4726", 0, 0.74),
        paper,
        0.002,
    )
    box("Folio", (0.087, 0, 0.006), (0.279, 0.204, 0.005), stock, paper, 0.001)
    box("Index tab", (0.191, -0.109, 0), (0.055, 0.028, 0.005), copper, paper)
    inscription(
        "Header",
        "FILE  /  07",
        (0.190, 0.021, 0.009),
        (0, 0, -pi / 2),
        0.021,
        navy,
        paper,
    )
    box("Rule", (0.168, 0, 0.009), (0.004, 0.171, 0.001), copper, paper)
    for i in range(11):
        w = 0.162 if i % 4 != 3 else 0.093
        box(
            "Type",
            (0.146 - i * 0.016, 0.081 - w / 2, 0.009),
            (0.002, w, 0.0006),
            dark,
            paper,
        )
    for i in range(5):
        h = (0.013, 0.028, 0.016, 0.033, 0.026)[i]
        box(
            "Chart",
            (0.08 + h / 2, -0.042 - i * 0.009, 0.01),
            (h, 0.006, 0.001),
            teal,
            paper,
        )
    return paper


def channels(clips, t):
    """Persistent possession and independent gaze and gesture envelopes."""
    weight = lift = read = nod = look = typing = 0
    for c in clips:
        if t < c["start"]:
            continue
        dt = t - c["start"]
        span = c["end"] - c["start"]
        u = sat(dt / span)
        w = smooth(min(dt, span - dt) / max(0.02, c["blend"]))
        kind = c["kind"]
        if kind == "pickup":
            weight = smooth(u / 0.46)
            lift = smooth((u - 0.53) / 0.47)
        if kind == "read":
            read = max(read, w)
        if kind in ("nod", "listen"):
            nod += w * (0.154 if kind == "nod" else 0.058) * sin(u * 2 * pi)
        if kind == "look_down":
            look += 0.47 * w
        if kind == "type":
            typing = max(typing, w)
    return weight, lift, read, nod, look, typing


def file_pose(document, t, f, root, pelvis, weight, lift, read):
    # During possession the same rigid page drives both IK chains.
    base = Vector((0.756, 0, 0.789))
    local = pelvis + Vector(
        (
            0.363 + 0.018 * read * sin(2.07 * t),
            0.01 * sin(2.5 * t),
            0.259 + 0.062 * read + 0.011 * sin(2.21 * t),
        )
    )
    yaw = root.rotation_euler.z
    loc = base.lerp(root.location + rot("Z", yaw) @ (local * root.scale.x), lift)
    tilt = lift * (0.923 + 0.16 * read + 0.057 * sin(t * 2.44))
    document.location = loc
    document.rotation_euler = (0.03 * lift * sin(t * 1.69), -tilt, lift * yaw)
    key(document, f, "location", "rotation_euler")
    return loc, document.rotation_euler.to_matrix()


def solve(side, shoulder, elbow, wrist, hand, target, amount, typing, *, pole_hint=None):
    """Wrist blending followed by a two-link solve with a low, lateral elbow pole."""
    a, b = 0.319, 0.279
    q = hand.to_quaternion()
    goal = rot("Y", -pi / 2 - 0.19 + typing * 0.4)
    q = q.slerp(goal.to_quaternion(), amount)
    grasp = target - goal @ Vector((0, 0, -0.106))
    mid = wrist.lerp(grasp, amount)
    mid.z += 0.142 * sin(pi * amount)
    delta = mid - shoulder
    axis = delta.normalized()
    dist = min(0.5975, max(0.085, delta.length))
    wrist = shoulder + axis * dist
    x = (a * a - b * b + dist * dist) / (2 * dist)
    # Pulling a suitcase puts the forearm almost parallel to the downward
    # reach pole. A rearward pole keeps the elbow on the same side as the
    # shoulder passes over the grip. Other actions retain their original pole.
    pole = (elbow - shoulder).normalized().lerp(
        Vector(pole_hint if pole_hint is not None else (-0.48, side * 0.45, -0.9)), amount
    )
    elbow = (
        shoulder
        + axis * x
        + (pole - axis * axis.dot(pole)).normalized() * sqrt(max(0, a * a - x * x))
    )
    down = Vector((0, 0, -1))

    def aim(v):
        return down.rotation_difference(v.normalized()).to_matrix().to_4x4()

    return (
        elbow,
        wrist,
        aim(elbow - shoulder),
        aim(wrist - elbow),
        q.to_matrix().to_4x4(),
    )


def extra(deforms, bones, tag, side, grip, t):
    from human import pose

    for prefix, base in [
        ("Shoulder", "Spine"),
        ("Toe", "Foot"),
        ("IK.Palm", "Hand"),
        ("IK.Sole", "Foot"),
    ]:
        deforms[prefix + tag] = deforms[base if base == "Spine" else base + tag]
    for i, k in enumerate(DIGITS):
        pre = deforms["Hand" + tag]
        for joint in (1, 2):
            name = k + str(joint) + tag
            pt = Vector(bones[name][0])
            bend = (0.141 + 0.027 * (3 - i) + 0.027 * sin(2 * t + 0.31 * i)) * (
                1 - grip
            ) + (0.23 if joint == 1 else 0.45) * grip
            if i == 4:
                bend = 0.16 + 0.36 * grip
            pre = pre @ pose(pt, rot("X", -side * bend), pt)
            deforms[name] = pre


def cyclorama(root):
    # Curved, inward-facing wall with a tangent transition at the floor.
    sections = 72
    verts = []
    faces = []
    for row, (radius, z) in enumerate(
        [(3.6, 0), (4.07, 0.09), (4.45, 0.35), (4.71, 0.73), (4.8, 1.2), (4.8, 7)]
    ):
        for i in range(sections):
            a = i * 2 * pi / sections
            verts.append((radius * cos(a), radius * sin(a), z))
            if row:
                a0 = (row - 1) * sections + i
                a1 = (row - 1) * sections + (i + 1) % sections
                faces.append((a0, a0 + sections, a1 + sections, a1))
    mesh("Cove", verts, faces, mat("374350", 0, 0.82), parent=root, smooth=True)
