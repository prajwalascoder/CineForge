"""Meridian mannequin. Bind in metric rest space and bake planted-foot IK onto bones."""

import math
from math import cos, pi, sin, sqrt

import bpy
from kit import (
    add,
    ball,
    box,
    copper,
    cyl,
    dark,
    ivory,
    key,
    loft,
    mat,
    mix,
    navy,
    rubber,
    sat,
    smooth,
    steel,
    teal,
    zero,
)
from mathutils import Matrix, Vector


def rotation(axis, angle):
    return Matrix.Rotation(angle, 4, axis)


def shift(v):
    return Matrix.Translation(v)


def pose(head, rot, rest):
    return shift(head) @ rot @ shift(-Vector(rest))


def ik(a, b, normal, length):
    delta = b - a
    axis = delta.normalized()
    pole = normal - axis * normal.dot(axis)
    mid = (a + b) / 2 + pole.normalized() * sqrt(
        max(0, length**2 - delta.length_squared / 4)
    )
    return mid


def align(bone):
    return (
        Vector((0, 0, -1)).rotation_difference(bone.normalized()).to_matrix().to_4x4()
    )


def build(root, obj, job, sample, fps, length, evaluate=None):
    film = job["scene"].get("film")
    if film:
        import acting
    identity = job["characters"].get(
        obj["asset_id"],
        {
            "height": 1.8,
            "coat": "#244b5c",
            "skin": "#c5976a",
            "build": 1,
            "wardrobe": "jacket",
            "hat": False,
            "helmet": False,
            "badge": True,
        },
    )
    profile = identity.get("persona")
    if profile:
        import atlas

        identity = dict(
            identity,
            helmet="helmet" in profile["accessories"],
            badge="badge" in profile["accessories"],
        )
    scale = identity["height"] / 1.8
    root.scale *= scale
    width = identity["build"]
    cut = profile["body"] if profile else "neutral"
    if cut == "female":
        width *= 0.90
    uniform = identity["wardrobe"] != "jacket"
    if profile:
        uniform = profile["collection"] in ("aviation", "rescue", "industrial")
    # Allow clearance for the swinging thigh below the work jacket.
    workwear = identity["wardrobe"] == "workwear"
    coat = mat(identity["coat"], 0.06, 0.72, 63)
    textile = mat(profile["trousers"] if profile else "233242", 0, 0.81, 55)
    lapel = mat("192c36", 0, 0.67, 66)
    leather = mat("291e1d", 0.05, 0.41, 32)
    skin = mat(identity["skin"], 0.02, 0.63)
    bones = {
        "Pelvis": ((0, 0, 0.93), (0, 0, 1.045), None),
        "Spine": ((0, 0, 1.045), (0, 0, 1.495), "Pelvis"),
        "Head": ((0, 0, 1.495), (0, 0, 1.78), "Spine"),
    }
    for side, tag in [(1, ".L"), (-1, ".R")]:
        hip = (0, side * 0.097, 0.93)
        knee = (0, side * 0.097, 0.5)
        ankle = (0, side * 0.097, 0.07)
        shoulder = (0, side * 0.214 * width, 1.435)
        elbow = (0, shoulder[1], 1.116)
        wrist = (0, shoulder[1], 0.837)
        bones.update(
            {
                "Thigh" + tag: (hip, knee, "Pelvis"),
                "Shin" + tag: (knee, ankle, "Thigh" + tag),
                "Foot" + tag: (ankle, (0.18, side * 0.097, 0.07), "Shin" + tag),
                "Arm" + tag: (shoulder, elbow, "Spine"),
                "Forearm" + tag: (elbow, wrist, "Arm" + tag),
                "Hand" + tag: (wrist, (0, shoulder[1], 0.665), "Forearm" + tag),
            }
        )
    if profile:
        bones = atlas.chain(bones)
    data = bpy.data.armatures.new("Atlas-1" if profile else "Meridian biped")
    rig = add("Investigator • skeleton", data, parent=root)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (head, tail, parent) in bones.items():
        b = data.edit_bones.new(name)
        if name.startswith("IK.") or name == "Root":
            b.use_deform = False
        b.head = head
        b.tail = tail
        if parent:
            b.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    data.display_type = "STICK"

    def bind(o, bone, lower=None, seam=0, fade=0.07):
        # Modifiers act in object space. Weights use rest-space heights.
        o.data = o.data.copy()  # Deform weights belong to the mesh, not the object.
        groups = [o.vertex_groups.new(name=k) for k in [bone, lower] if k]
        if lower:
            for v in o.data.vertices:
                w = smooth((v.co.z + o.location.z - seam) / fade + 0.5)
                groups[0].add([v.index], w, "REPLACE")
                groups[1].add([v.index], 1 - w, "REPLACE")
        else:
            groups[0].add(list(range(len(o.data.vertices))), 1, "REPLACE")
        mod = o.modifiers.new("Skin • " + bone, "ARMATURE")
        mod.object = rig
        mod.use_deform_preserve_volume = True
        return o

    def garment(name, rings, color, bone, lower=None, seam=0):
        o = loft(name, rings, color, root, 28)
        return bind(o, bone, lower, seam, 0.13)

    garment(
        "Tailored coat",
        [
            (
                z,
                x + (0.015 if workwear and z <= 0.905 else 0),
                (y + (0.017 if workwear and z <= 0.905 else 0))
                * width
                * (
                    1.135
                    if cut == "female" and z < 1
                    else 0.965
                    if cut == "female" and 1 < z < 1.22
                    else 1.05
                    if cut == "male" and z > 1.28
                    else 1
                ),
                dx,
                0,
            )
            for z, x, y, dx in [
                (0.886, 0.155, 0.185, 0),
                (0.905, 0.161, 0.186, 0),
                (0.998, 0.148, 0.176, 0),
                (1.072, 0.131, 0.161, 0),
                (1.15, 0.129, 0.162, 0),
                (1.31, 0.14, 0.188, 0.006),
                (1.396, 0.131, 0.221, 0.004),
                (1.445, 0.119, 0.23, 0),
                (1.479, 0.095, 0.2, 0),
                (1.51, 0.08, 0.117, 0),
                (1.531, 0.074, 0.081, 0),
            ]
        ],
        coat,
        "Spine",
        "Pelvis",
        1.04,
    )
    garment(
        "Waist",
        [
            (0.816, 0.118, 0.134),
            (0.86, 0.141, 0.169),
            (0.93, 0.148, 0.175),
            (1.019, 0.138, 0.161),
        ],
        textile,
        "Pelvis",
    )
    garment(
        "Neck",
        [(1.469, 0.064, 0.063), (1.544, 0.065, 0.059), (1.643, 0.063, 0.064)],
        skin,
        "Neck" if profile else "Head",
    )
    garment(
        "Stand collar",
        [
            (1.48, 0.097, 0.111),
            (1.496, 0.098, 0.106),
            (1.55, 0.087, 0.083),
            (1.553, 0.082, 0.079),
        ],
        lapel,
        "Spine",
    )
    head = garment(
        "Faceless porcelain",
        [
            (z, x, y, dx, 0)
            for z, x, y, dx in [
                (1.558, 0.042, 0.047, 0.053),
                (1.57, 0.077, 0.064, 0.03),
                (1.602, 0.096, 0.075, 0.016),
                (1.647, 0.104, 0.086, 0.009),
                (1.693, 0.105, 0.089, 0),
                (1.726, 0.1, 0.087, -0.004),
                (1.756, 0.088, 0.079, -0.008),
                (1.784, 0.06, 0.059, -0.012),
                (1.797, 0.031, 0.033, -0.011),
                (1.80, 0.006, 0.008, -0.011),
            ]
        ],
        skin,
        "Head",
    )
    head.modifiers.new("Polished sculpt", "SUBSURF").levels = 1
    if identity["helmet"] or identity["hat"]:
        cap = ivory if identity["helmet"] else coat
        bind(
            ball("Crown", (-0.008, 0, 1.736), (0.119, 0.103, 0.088), cap, root), "Head"
        )
        bind(ball("Visor", (0.065, 0, 1.717), (0.107, 0.102, 0.011), cap, root), "Head")
    if obj.get("airside"):
        from finishes import finish
        for side in (-1,1):
            bind(ball("Ear defender",(-.021,side*.093,1.659),(.057,.033,.069),lapel,root),"Head")
            bind(ball("Cup",(-.021,side*.114,1.659),(.045,.018,.052),coat,root),"Head")
        for h,rx,ry in [(1.145,.133,.167),(1.241,.14,.183)]:
            garment("Reflective vest strip",[(h-.022,rx,ry*width,.004,0),(h+.022,rx+.004,(ry+.005)*width,.004,0)],finish("retroreflective"),"Spine")
        for side in (-1,1):
            for z in (.327,.415):
                garment("Ankle tape",[(z,.081,.079,0,side*.097),(z+.029,.081,.079,0,side*.097)],finish("retroreflective"),"Shin"+(".L" if side>0 else ".R"))
    if not profile or profile["collection"] not in ("business", "formal", "aviation"):
        bind(box("Zip", (0.147, 0, 1.24), (0.011, 0.009, 0.46), steel, root), "Spine")
    if identity["badge"]:
        bind(
            box(
                "ID sleeve",
                (0.146, -0.082, 1.327),
                (0.015, 0.082, 0.105),
                navy,
                root,
                0.004,
            ),
            "Spine",
        )
        bind(
            box("Pass", (0.155, -0.082, 1.324), (0.005, 0.07, 0.078), ivory, root),
            "Spine",
        )
        bind(
            box("Chip", (0.16, -0.082, 1.329), (0.005, 0.041, 0.023), teal, root),
            "Spine",
        )
    for side, tag in [(1, ".L"), (-1, ".R")]:
        y = side * 0.097
        ay = side * 0.214 * width

        def leg(z, x, w, dx=0, y=y):
            taper = 1 - 0.24 * smooth((z - 0.82) / 0.12) if workwear else 1
            return z, x * taper, w * taper, dx, y

        garment(
            "Wool trousers",
            [
                leg(z, x, w, dx)
                for z, x, w, dx in [
                    (0.094, 0.072, 0.065, 0),
                    (0.119, 0.077, 0.066, 0),
                    (0.168, 0.071, 0.064, 0),
                    (0.252, 0.074, 0.063, -0.008),
                    (0.334, 0.083, 0.075, -0.013),
                    (0.397, 0.081, 0.071, -0.008),
                    (0.458, 0.078, 0.072, 0.003),
                    (0.49, 0.089, 0.078, 0.006),
                    (0.515, 0.092, 0.077, 0.007),
                    (0.542, 0.09, 0.078, 0.001),
                    (0.617, 0.104, 0.086, 0),
                    (0.744, 0.117, 0.092, 0),
                    (0.852, 0.122, 0.094, 0),
                    (0.938, 0.104, 0.085, 0),
                ]
            ],
            textile,
            "Thigh" + tag,
            "Shin" + tag,
            0.50,
        )
        for title, rings, m in [
            (
                "Oxford sole",
                [
                    (0.0, 0.143, 0.053, 0.063, y),
                    (0.011, 0.15, 0.059, 0.065, y),
                    (0.029, 0.148, 0.06, 0.065, y),
                ],
                rubber,
            ),
            (
                "Derby",
                [
                    (0.025, 0.147, 0.06, 0.065, y),
                    (0.049, 0.146, 0.059, 0.065, y),
                    (0.075, 0.129, 0.054, 0.048, y),
                    (0.09, 0.085, 0.054, 0.012, y),
                    (0.145, 0.069, 0.053, -0.004, y),
                ],
                leather,
            ),
        ]:
            garment(title, rings, m, "Foot" + tag)
        garment(
            "Jacket sleeve",
            [
                (z, w, w * 0.94, 0, ay)
                for z, w in [
                    (0.834, 0.048),
                    (0.859, 0.06),
                    (0.932, 0.063),
                    (1.02, 0.071),
                    (1.078, 0.063),
                    (1.103, 0.067),
                    (1.129, 0.069),
                    (1.156, 0.064),
                    (1.253, 0.072),
                    (1.348, 0.077),
                    (1.411, 0.076),
                    (1.459, 0.06),
                    (1.479, 0.034),
                    (1.482, 0.015),
                ]
            ],
            coat,
            "Arm" + tag,
            "Forearm" + tag,
            1.116,
        )
        bind(
            cyl("Knit cuff", (0, ay, 0.854), 0.052, 0.044, lapel, root), "Forearm" + tag
        )
        if uniform:
            bind(
                cyl("Rank stripe", (0, ay, 0.923), 0.065, 0.017, copper, root),
                "Forearm" + tag,
            )
        if profile:
            atlas.hand(bind, root, bones, tag, side, ay, skin)
        else:
            bind(
                ball("Palm", (0.003, ay, 0.782), (0.044, 0.032, 0.075), skin, root),
                "Hand" + tag,
            )
            for j in range(4):
                bind(
                    ball(
                        "Finger",
                        (
                            -0.025 + 0.019 * j,
                            ay - side * 0.008,
                            0.722 + 0.005 * abs(j - 2),
                        ),
                        (0.011, 0.016, 0.049 - 0.004 * abs(j - 2)),
                        skin,
                        root,
                        n=12,
                    ),
                    "Hand" + tag,
                )
            bind(
                ball(
                    "Thumb",
                    (0.041, ay - side * 0.013, 0.763),
                    (0.018, 0.019, 0.042),
                    skin,
                    root,
                    (0, -0.37, 0),
                    14,
                ),
                "Hand" + tag,
            )
        if side == -1 and (not profile or "watch" in profile["accessories"]):
            bind(
                cyl("Timepiece", (0, ay, 0.829), 0.048, 0.031, dark, root),
                "Forearm" + tag,
            )
            bind(
                cyl(
                    "Dial",
                    (0, ay - 0.049, 0.829),
                    0.023,
                    0.009,
                    steel,
                    root,
                    (pi / 2, 0, 0),
                ),
                "Forearm" + tag,
            )
    if profile:
        atlas.styling(root, rig, bind, identity, width)
    if obj.get("clip_id"):
        from retarget import bake

        bake(rig, root, job["clips"][obj["clip_id"]], length, obj.get("motion"))
        return (0, 0, 0.956), 5.36
    clips = [a for a in job["scene"]["actions"] if a["target"] == obj["id"]]
    if not clips:
        kind = obj["animation"]
        if kind == "run" and not profile:
            kind = "walk"
        clips = [
            {
                "start": 0,
                "end": length / fps,
                "kind": kind,
                "distance": length / fps * 1.12,
                "angle": 90,
                "blend": 0.4,
            }
        ]
    if any(a["kind"] == "hold" for a in clips):
        bind(
            box(
                "Field notebook",
                (0.022, -0.214 * width, 0.727),
                (0.124, 0.027, 0.178),
                teal,
                root,
                0.007,
            ),
            "Hand.R",
        )
    if film:
        # Bound tailoring details follow the same bones as the garment.
        for side, tag in [(1, ".L"), (-1, ".R")]:
            for j in range(3):
                bind(
                    cyl(
                        "Cuff button",
                        (0, side * (width * 0.214 + 0.062), 0.884 + 0.023 * j),
                        0.008,
                        0.005,
                        copper,
                        root,
                        (pi / 2, 0, 0),
                        10,
                    ),
                    "Forearm" + tag,
                )
            if not profile or uniform:
                bind(
                    box(
                        "Shoulder seam",
                        (0, side * 0.169 * width, 1.475),
                        (0.148, 0.046, 0.012),
                        lapel,
                        root,
                        0.004,
                    ),
                    "Spine",
                )
            for j in range(3):
                bind(
                    box(
                        "Eyelet",
                        (0.077 + j * 0.018, side * 0.097, 0.091 - 0.003 * j),
                        (0.008, 0.088, 0.008),
                        lapel,
                        root,
                        0.002,
                    ),
                    "Foot" + tag,
                )
        for j in range(2 if profile else 5):
            bind(
                cyl(
                    "Placket",
                    (0.143, 0, 1.115 + 0.068 * j),
                    0.009,
                    0.012,
                    dark,
                    root,
                    (0, pi / 2, 0),
                    12,
                ),
                "Spine",
            )
    document = (
        atlas.folder()
        if profile and any(c["kind"] == "pickup" for c in clips)
        else None
    )
    origin = Vector(obj["position"])
    if profile:
        import locomotion

        if clips[0]["kind"] in ("upstairs", "downstairs"):
            locomotion.stairs(origin, scale, clips[0]["kind"] == "downstairs")
    previous = {}
    rest = {b.name: b.matrix_local.copy() for b in data.bones}
    for f in range(length):
        t = f / fps
        x = y = seated = lean = gaze = heading = reach = point = wave = walk = 0.0
        feet = {-1: Vector(zero), 1: Vector(zero)}
        cycle = phase = running = climb_height = 0
        swivel = {-1: 0, 1: 0}
        pitch = {-1: 0, 1: 0}
        contact = None
        for clip in clips:
            if t < clip["start"]:
                continue
            k = clip["kind"]
            span = clip["end"] - clip["start"]
            u = sat((t - clip["start"]) / span)
            weight = smooth(min(u, 1 - u) * span / max(0.001, clip["blend"]))
            if profile and k in ("upstairs", "downstairs"):
                advance, climb_height, cycle = locomotion.climb(
                    feet, u, k == "downstairs"
                )
                x += advance
                walk = weight
                continue
            if profile and k == "run":
                advance, phase, roll = locomotion.jogging(
                    feet, clip["distance"] / scale, u
                )
                angle = heading + obj["rotation"][2]
                x += advance * cos(angle)
                y += advance * sin(angle)
                if u < 1:
                    cycle = phase
                    pitch = roll
                    running = walk = weight
                continue
            if k == "walk":
                dist = clip["distance"] / scale
                if film:
                    advance, phase, roll = acting.stride(
                        feet, dist, u, clip.get("gait") or "normal"
                    )
                    angle = heading + obj["rotation"][2]
                    x += advance * cos(angle)
                    y += advance * sin(angle)
                    if u < 1:
                        cycle = phase
                        pitch = roll
                        walk = weight
                    continue
                steps = max(2, round(dist / 0.535) + 1)
                ticks = u * steps
                stride = dist / (steps - 1)
                progress = sat((ticks - 0.5) / (steps - 1))
                x += dist * progress
                for side in (-1, 1):
                    parity = int(side == 1)
                    idx = math.floor((ticks - parity) / 2) * 2 + parity
                    a = max(0, idx - 1) * stride
                    b = min(dist, (idx + 1) * stride)
                    offset = mix(a, b, smooth(ticks - idx)) - progress * dist
                    feet[side].x += offset
                    feet[side].z += 0.107 * sin(pi * sat(ticks - idx)) ** 2
                walk += weight
            if k == "look":
                gaze = math.radians(clip["angle"] or 42) * sin(math.tau * u) * weight
            if k == "turn":
                angle = math.radians(clip["angle"] or 90)
                heading += angle * smooth(u)
                if film and 0 < u < 1:
                    steps = max(1, math.ceil(abs(angle) / 1.34))
                    for side in (-1, 1):
                        clock = smooth(u) * steps
                        phase = sat((clock % 1) * 2 - (side * angle < 0))
                        swivel[side] = angle * (smooth(phase) - clock % 1) / steps
                        pivot = Vector((0.018 + side * 0.019, side * 0.097, 0))
                        feet[side] += rotation("Z", swivel[side]) @ pivot - pivot
                        feet[side].z += 0.068 * sin(pi * phase) ** 2
                    gaze += 0.18 * angle * sin(pi * u)
            if k in ("sit", "rise"):
                seated = smooth(u) if k == "sit" else 1 - smooth(u)
                lean = 0.44 * sin(pi * u) ** 2
            if k in ("reach", "hold", "point"):
                reach = weight
                if film and weight and clip.get("contact") is not None:
                    contact = clip["contact"]
                if k == "point":
                    point = weight
            if k == "wave":
                wave = weight
        # Shift into the work station after clearing the chair.
        activity = obj.get("interaction")
        if activity == "seated":
            seated = 1.0
            phase_offset = obj["position"][0] * 3 + obj["position"][1] * 2
            gaze += 0.28 * sin(t * 0.87 + phase_offset)
            lean += 0.065 + 0.043 * sin(1.3 * t + phase_offset)
        if activity == "guide":
            gaze = -0.32 + 0.49 * smooth(t * fps / length)
            lean = 0.19 * reach
        side_step = sample("location", t, origin)
        # The feet take alternating lateral steps when an actor moves across the set.
        for tr in job["scene"]["tracks"]:
            if tr["target"] != obj["id"] or tr["channel"] != "location":
                continue
            for left, right in zip(tr["keys"], tr["keys"][1:]):
                if not left["time"] <= t < right["time"]:
                    continue
                delta = right["value"][1] - left["value"][1]
                if abs(delta) < 1e-5:
                    continue
                phase = (t - left["time"]) / (right["time"] - left["time"])
                for side in (1, -1):
                    u = sat(phase * 1.58 - (0.58 if side * delta < 0 else 0))
                    if film:
                        u = sat(phase * 2.08 - (1.08 if side * delta < 0 else 0))
                    feet[side].y += (
                        left["value"][1] + delta * smooth(u) - side_step.y
                    ) / scale
                    feet[side].z += 0.084 * sin(pi * u) ** 2
                walk = max(walk, sin(phase * pi))
        root.location = side_step + Vector((x * scale, y * scale, climb_height * scale))
        root.rotation_euler.z = sample("rotation", t, obj["rotation"])[2] + heading
        key(root, f, "location", "rotation_euler")
        pelvis = Vector(
            (
                -0.395 * seated,
                walk * 0.018 * sin(t * 6.2),
                0.917
                - 0.355 * seated
                + 0.004 * sin(2.67 * t)
                - walk * (0.045 + 0.012 * cos(t * 12)),
            )
        )
        if film:
            pelvis.y = walk * 0.034 * sin(cycle) + 0.008 * sin(t * 1.67) * (
                1 - walk
            ) * (1 - seated)
            pelvis.z += walk * (0.024 + 0.012 * cos(t * 12) - 0.016 * cos(2 * cycle))
            pelvis.x += 0.024 * walk * sin(cycle * 2 - 0.24) - 0.016 * reach
            if seated:
                lean += 0.24 * reach
            elif contact is not None:
                lean += 0.15 * reach
        if profile:
            grasp, lift, reading, nod, look, typing = atlas.channels(clips, t)
            for layer in job["scene"].get("gestures", []):
                if (
                    layer["target"] != obj["id"]
                    or not layer["start"] <= t <= layer["end"]
                ):
                    continue
                amount = layer["strength"]
                ease = (
                    smooth(min(t - layer["start"], layer["end"] - t) / layer["blend"])
                    * amount
                )
                if layer["kind"] == "wave":
                    wave = ease
                elif layer["kind"] == "point":
                    reach = point = ease
                else:
                    extra = atlas.channels([layer], t)
                    nod += extra[3] * amount
                    look += extra[4] * amount
            bending = grasp * (1 - lift)
            lean += 0.16 * running
            lean += 0.53 * bending + 0.10 * typing + 0.036 * reading
            pelvis.z -= 0.057 * bending + 0.014 * walk
            # Transfer weight onto the support side before the free leg crosses.
            pelvis.y += (
                0.032 * (sin(phase * 2 * pi) if walk and cycle == 0 else 0)
                if any(
                    tr["target"] == obj["id"]
                    and tr["channel"] == "location"
                    and tr["keys"][0]["time"] <= t < tr["keys"][-1]["time"]
                    for tr in job["scene"]["tracks"]
                )
                else 0
            )
            if document:
                doc_pos, doc_rot = atlas.file_pose(
                    document, t, f, root, pelvis, grasp, lift, reading
                )
        if film and seated:
            for side in (-1, 1):
                # Keep the shoes planted as the pelvis travels back into the chair.
                feet[side].x -= 0.045 * seated
                feet[side].y -= side * 0.021 * seated
        # Solve the highest feasible hip before solving knees. No foot sliding to shorten reach.
        for sign in (1, -1):
            delta = (
                feet[sign]
                + Vector(
                    (0.018 + sign * 0.019 + 0.045 * seated, sign * 0.021 * seated, 0.07)
                )
                - pelvis
            )
            pelvis.z = min(
                pelvis.z,
                feet[sign].z
                + 0.07
                + sqrt(
                    max(0, (0.852 if profile else 0.859) ** 2 - delta.x**2 - delta.y**2)
                ),
            )
        deforms = {"Pelvis": shift(pelvis - Vector((0, 0, 0.93)))}
        spine = rotation(
            "Y", lean + 0.075 * seated + 0.035 * walk + 0.013 * sin(2.8 * t)
        ) @ rotation("Z", 0.053 * walk * sin(6 * t))
        if film:
            yaw = 0.091 * walk * cos(cycle - 0.32)
            deforms["Pelvis"] = pose(pelvis, rotation("Z", yaw), bones["Pelvis"][0])
            spine = (
                rotation(
                    "Y", lean + 0.075 * seated + 0.06 * walk + 0.012 * sin(2.81 * t)
                )
                @ rotation("X", 0.026 * walk * sin(cycle - 0.22))
                @ rotation("Z", -0.86 * yaw + 0.019 * sin(1.81 * t))
            )
            gaze += (
                0.025 * sin(t * 1.29) + 0.042 * walk * cos(cycle - 0.42) - reach * 0.19
            )
        deforms["Spine"] = pose(
            pelvis + Vector((0, 0, 0.115)), spine, bones["Spine"][0]
        )
        neck = deforms["Spine"] @ Vector(bones["Head"][0])
        deforms["Head"] = pose(
            neck,
            rotation("Z", gaze)
            @ rotation("Y", lean * 0.6 + 0.13 * seated + 0.026 * sin(2.4 * t)),
            bones["Head"][0],
        )
        if profile:
            deforms["Root"] = Matrix.Identity(4)
            tilt = (
                nod
                + look
                + 0.12 * typing
                + 0.42 * grasp
                + 0.14 * bending
                + 0.119 * reading
                + 0.018 * sin(t * 3.07)
            )
            glance = gaze + 0.126 * reading * sin(1.89 * t) + 0.04 * sin(t * 1.64)
            deforms["Neck"] = pose(
                neck,
                rotation("Z", glance * 0.42) @ rotation("Y", tilt * 0.4 + lean * 0.65),
                bones["Neck"][0],
            )
            skull = deforms["Neck"] @ Vector(bones["Head"][0])
            deforms["Head"] = pose(
                skull,
                rotation("Z", glance)
                @ rotation(
                    "Y", tilt + 0.46 * lean + 0.04 * seated + 0.035 * sin(t * 1.27)
                ),
                bones["Head"][0],
            )
        for side, tag in [(1, ".L"), (-1, ".R")]:
            hip = pelvis + Vector((0, side * 0.097, 0))
            foot = (
                Vector(
                    (
                        0.018 + side * 0.019 + 0.045 * seated,
                        side * (0.097 + 0.021 * seated),
                        0.07,
                    )
                )
                + feet[side]
            )

            knee = ik(hip, foot, Vector((1, side * 0.062, 0)), 0.43)
            for k, h, rot in [
                ("Thigh", hip, align(knee - hip)),
                ("Shin", knee, align(foot - knee)),
                (
                    "Foot",
                    foot,
                    rotation("Z", swivel[side]) @ rotation("Y", pitch[side]),
                ),
            ]:
                deforms[k + tag] = pose(h, rot, bones[k + tag][0])
            shoulder = deforms["Spine"] @ Vector(bones["Arm" + tag][0])
            arm_angle = feet[side].x * 1.16 - 0.025 - 0.21 * seated
            if film:
                arm_angle = (
                    side * 0.318 * walk * cos(cycle - 0.43) - 0.06 - 0.245 * seated
                )
            forward = reach if side == -1 else 0
            if document and not cycle and walk:
                # Hold the arms beside the torso while crossing a desk edge.
                arm_angle = -0.06 + 0.032 * side * walk
            arm_angle += running * (side * 0.20 * cos(cycle - 0.36) - 0.15)
            upper = rotation(
                "X", side * (0.085 + 0.12 * seated + wave * (1 if side == 1 else 0))
            ) @ rotation(
                "Y",
                arm_angle
                - (0.88 - 0.49 * seated) * forward
                - 0.5 * point * (side == -1),
            )
            elbow = shoulder + upper @ Vector((0, 0, -0.319))
            lower = upper @ rotation(
                "Y",
                -0.22
                - 0.82 * running
                - 1.12 * seated
                - 0.47 * forward
                + 0.77 * forward * seated,
            )
            if wave and side == 1:
                lower = upper @ rotation("X", wave * (2.18 + 0.29 * sin(t * 6)))
            wrist = elbow + lower @ Vector((0, 0, -0.279))
            hand = lower @ rotation("Y", 0.16 * seated)
            contact_grip = 0
            if side == -1 and activity in ("roller", "guide"):
                if activity == "roller":
                    local = Vector((-0.079, -0.45, 0.945))
                    contact_grip = 1
                else:
                    from transit import transport

                    u = f / length
                    contact_grip = smooth((u - 0.265) / 0.115) * smooth(
                        (0.705 - u) / 0.115
                    )
                    local = Vector((0.38, transport(t, length / fps) - 0.07, 0.986))
                if contact_grip:
                    elbow, wrist, upper, lower, hand = atlas.solve(
                        side, shoulder, elbow, wrist, hand, local, contact_grip, 0,
                        pole_hint=(-1, -0.46, -0.11) if activity == "roller" else None,
                    )
            elif profile and (grasp or typing):
                if typing:
                    target = Vector(
                        (0.841, side * 0.109, 0.847 + 0.009 * sin(18 * t + side))
                    )
                else:
                    # Initially pinch the near corners. As the page clears the desk,
                    # settle the fingers further up the two outside edges.
                    edge = -0.047 + 0.055 * lift
                    target = doc_pos + doc_rot @ Vector((edge, side * 0.127, 0.006))
                local = rotation("Z", -root.rotation_euler.z) @ (
                    (target - root.location) / root.scale.x
                )
                elbow, wrist, upper, lower, hand = atlas.solve(
                    side,
                    shoulder,
                    elbow,
                    wrist,
                    hand,
                    local,
                    max(grasp, typing),
                    typing,
                )
            elif side == -1 and contact is not None:
                goal = acting.touch(t, contact, evaluate)
                local = rotation("Z", -root.rotation_euler.z) @ (
                    (goal - root.location) / root.scale.x
                )
                elbow, wrist, upper, lower, hand = acting.solve_arm(
                    shoulder, local, reach, elbow, wrist, hand
                )
            for k, h, r in [
                ("Arm", shoulder, upper),
                ("Forearm", elbow, lower),
                ("Hand", wrist, hand),
            ]:
                deforms[k + tag] = pose(h, r, bones[k + tag][0])
            if profile:
                atlas.extra(deforms, bones, tag, side, max(grasp, contact_grip), t)
        for name, (_, _, parent) in bones.items():
            pb = rig.pose.bones[name]
            parent_matrix = deforms[parent].inverted() if parent else Matrix.Identity(4)
            pb.matrix_basis = (
                rest[name].inverted() @ parent_matrix @ deforms[name] @ rest[name]
            )
            if profile and f and pb.rotation_quaternion.dot(previous[name]) < 0:
                pb.rotation_quaternion.negate()
            if profile:
                previous[name] = pb.rotation_quaternion.copy()
            key(pb, f, "location", "rotation_quaternion")
    return (0, 0, 0.956), 5.36
