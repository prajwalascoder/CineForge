"""Contact-led motion for a fitted, weighted MakeHuman armature. Blender only."""

from math import pi, sin, sqrt

from imports import read
from kit import box, key, line, mat, pivot
from mathutils import Matrix, Quaternion, Vector

V = Vector
I = Quaternion()


def rx(a):
    return Quaternion((1, 0, 0), a)


def ry(a):
    return Quaternion((0, 1, 0), a)


def rz(a):
    return Quaternion((0, 0, 1), a)


def ease(t):
    t = max(0, min(1, t))
    return t * t * t * (10 + t * (-15 + t * 6))


def solve(a, b, c, target, pole):
    """Fixed-length two-link solution. Project unreachable goals, report residual."""
    l, r = (b - a).length, (c - b).length
    ray = target - a
    d = max(abs(l - r) + 0.0001, min(ray.length, l + r - 0.0002))
    axis = ray.normalized()
    along = (d * d + l * l - r * r) / (2 * d)
    direction = (pole - axis * axis.dot(pole)).normalized()
    joint = a + axis * along + direction * sqrt(max(0, l * l - along * along))
    return (
        (b - a).rotation_difference(joint - a),
        (c - b).rotation_difference(a + d * axis - joint),
        abs(d - ray.length),
    )


class Rig:
    """Build pose deltas in armature space, then conjugate through each bind frame."""

    def __init__(self, arm):
        self.arm = arm
        self.bind = {b.name: b.matrix_local.to_quaternion() for b in arm.data.bones}
        self.head = {b.name: b.head_local.copy() for b in arm.data.bones}
        self.previous = {}
        self.max_error = 0

    def frame(self, f):
        self.f = f
        self.rot = {}
        self.pos = {}

    def origin(self, name):
        if name in self.pos:
            return self.pos[name]
        parent = self.arm.data.bones[name].parent
        h = self.head[name]
        if parent:
            h = self.origin(parent.name) + self.rot[parent.name] @ (
                h - self.head[parent.name]
            )
            self.rot[name] = self.rot[parent.name]
        else:
            self.rot[name] = I
        self.pos[name] = h
        return h

    def set(self, n, q):
        self.origin(n)
        bone = self.arm.pose.bones[n]
        parent = self.rot[bone.parent.name] if bone.parent else I
        bind = self.bind[n]
        local = bind.inverted() @ parent.inverted() @ q @ bind
        if n in self.previous and local.dot(self.previous[n]) < 0:
            local.negate()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = local
        key(bone, self.f, "rotation_quaternion")
        self.previous[n] = local
        self.rot[n] = q

    def limb(self, side, arm, goal, pole, tip):
        chain = (
            ("upperarm", "lowerarm", "wrist")
            if arm
            else ("upperleg", "lowerleg", "foot")
        )
        a, b, c = (
            name + ("01" if i < 2 else "") + side for i, name in enumerate(chain)
        )
        start = self.origin(a)
        shift = start - self.head[a]
        upper, lower, error = solve(
            start, self.head[b] + shift, self.head[c] + shift, goal, V(pole)
        )
        self.max_error = max(error, self.max_error)
        for j, rotation in enumerate((upper, lower)):
            for sub in ("01", "02"):
                self.set(chain[j] + sub + side, rotation)
        self.set(c, tip)
        return self.origin(c)

    def curl(self, side, amount):
        sign = 1 if side == ".L" else -1
        for i in range(2, 6):
            a = self.rot["wrist" + side]
            for j, bend in enumerate((0.78, 1.03, 0.55), 1):
                a = a @ ry(sign * bend * amount * 0.63) @ rx(bend * amount * 0.64)
                self.set(f"finger{i}-{j}" + side, a)

    def handle_frame(self, side):
        """Align the four knuckles with the rail, keeping the thumb inside."""
        knuckle = self.head["finger3-1" + side]
        along = (
            self.head["finger5-1" + side] - self.head["finger2-1" + side]
        ).normalized()
        wrist = self.head["wrist" + side] - knuckle
        outside = along.cross(wrist).normalized()
        up = outside.cross(along)
        return Matrix((outside, along, up)).to_quaternion()

    def wrap(self, side, amount):
        """Close the fingers under a longitudinal handle and oppose the thumb."""
        sign = 1 if side == ".L" else -1
        hand = self.rot["wrist" + side]
        for i in range(1, 6):
            # The fitted right thumb pad extends farther toward the handle
            # than the left. Offset the distal swing to clear the webbing.
            thumb = ((-32, -13, -12), (-28, -4, -34), (-18 if sign < 0 else -6, 2, -39))
            flex = ((1, 0, -36), (-30, 0, -6), (-26, 0, 19))
            if i == 5:
                flex = ((6, 0, -22), (-5, 0, -16), (-16, 0, -4))
            if i == 4:
                flex = ((2, 0, -32), (-24, 0, -13), (-24, 0, 10))
            if i == 2:
                flex = ((2, 0, -29), (-16, 0, -19), (-25, 0, 4))
            for j, (x, y, z) in enumerate(thumb if i == 1 else flex, 1):
                n = f"finger{i}-{j}" + side
                b = self.arm.data.bones[n]
                v = b.tail_local - b.head_local
                swing = (hand @ v).rotation_difference(V((sign * x, y, z)))
                self.set(n, I.slerp(swing, amount) @ hand)


def step_plan(carry):
    # New stance locations in metres. A turn is four planted changes of support.
    if carry:
        return [
            (6.2, 0.63, 0.31, 0),
            (6.88, 0.59, 0.74, 0),
            (7.52, 0.58, 1.16, 0),
            (8.18, 0.62, 1.46, 0),
            (8.86, 0.54, 1.46, 0),
        ]
    return [
        (0.55, 0.57, 0.38, 0),
        (1.14, 0.54, 0.92, 0),
        (1.71, 0.51, 1.46, 0),
        (2.25, 0.53, 1.99, 0),
        (2.82, 0.58, 2.43, 0),
        (3.43, 0.52, 2.43, 0),
        (4.85, 0.51, 2.43, 0.93),
        (5.39, 0.52, 2.43, 1.72),
        (5.94, 0.52, 2.43, 2.56),
        (6.5, 0.52, 2.43, pi),
        (7.05, 0.38, 2.43, pi),
        (7.52, 0.53, 2.01, pi),
        (8.09, 0.52, 1.5, pi),
        (8.64, 0.57, 1.07, pi),
        (9.27, 0.51, 1.07, pi),
    ]


def feet(t, carry=False, still=False):
    def mark(sign, x, yaw):
        return V((0, -x, 0.083)) + rz(yaw) @ V(
            (sign * (0.19 if carry or 0 < yaw < pi else 0.118), 0, 0)
        )

    feet = {s: (mark(s, 0, 0), 0, 0) for s in (-1, 1)}
    shift = 0
    for i, (start, duration, distance, angle) in enumerate(
        [] if still else step_plan(carry)
    ):
        side = 1 if i % 2 == 0 else -1
        if t < start - 0.22:
            break
        u = (t - start) / duration
        a = ease(u)
        last, heading, _ = feet[side]
        target = mark(side, distance, angle)
        lift = sin(pi * min(1, max(0, u))) ** 2
        point = last.lerp(target, a)
        point.z += lift * (0.085 if angle == heading else 0.061)
        point += rz(angle) @ V((side * 0.026 * lift, 0, 0))
        feet[side] = (point, heading + (angle - heading) * a, lift)
        shift += -side * 0.047 * (ease((u + 0.35) / 0.64) - ease((u - 0.49) / 0.65))
    return feet, shift


def case_mesh(root):
    group = pivot("Lift case", parent=root)
    rubber = mat("1e2528", rough=0.68)
    resin = mat("bc6727", rough=0.61, grain=65)
    box("Sealed case", (0, 0, -0.201), (0.382, 0.254, 0.295), resin, group, 0.028)
    for z in (-0.34, -0.129, -0.068):
        box("Case gasket", (0, 0, z), (0.396, 0.265, 0.014), rubber, group, 0.006)
    for x in (-0.125, 0.125):
        box(
            "Spring latch",
            (x, -0.135, -0.134),
            (0.033, 0.02, 0.069),
            rubber,
            group,
            0.005,
        )
    for s in (-1, 1):
        x = 0.211 * s
        line(
            "Case handhold",
            [
                (0.175 * s, -0.069, -0.115),
                (x, -0.069, 0),
                (x, 0.069, 0),
                (0.175 * s, 0.069, -0.115),
            ],
            0.01025,
            rubber,
            group,
        )
    return group


def ground_pose(rig, kind, t, f, case, grade=None):
    carry = kind == "lift"
    reach = (ease((t - 0.95) / 2.2) - ease((t - 4.02) / 2.01)) if carry else 0
    grip = ease((t - 1.63) / 1.7) if carry else 0
    load = 1 - ease((t - 4.02) / 2.01)
    contacts, shift = feet(t, carry, kind == "inspect")
    slope = {}
    height_shift = 0
    if grade:
        from support import contact

        for sign, (p, heading, lift) in contacts.items():
            sample = contact(grade, p.x, p.y, heading)
            p.z += sample.z
            height_shift += sample.z * 0.5
            if sample.normal[2] < 1:
                slope[sign] = V((0, 0, 1)).rotation_difference(V(sample.normal))
            rig.ground_error = max(rig.ground_error, sample.unevenness)
    left, right = contacts[1], contacts[-1]
    yaw = (left[1] + right[1]) * 0.5
    rot = rz(yaw)
    inverse = rot.inverted()
    step = inverse @ (left[0] - right[0])
    breath = 0.005 * sin(t * 1.7) + 0.002 * sin(t * 3.8)
    pelvis = (left[0] + right[0]) * 0.5
    pelvis.z = (
        0.962
        + 0.4 * breath
        - abs(step.y) * 0.097
        + 0.006 * (left[2] + right[2])
        - 0.427 * reach
    )
    pelvis.z += height_shift
    pelvis += rot @ V((shift + 0.006 * sin(1.52 * t), 0.142 * reach, 0))
    if kind == "stride":
        # Ease the body across double support instead of freezing it between steps.
        centers = [feet(t + dt, False)[0] for dt in (-0.15, -0.075, 0.075, 0.15)]
        pelvis.y = 0.32 * pelvis.y + 0.17 * sum(
            (a[1][0].y + a[-1][0].y) * 0.5 for a in centers
        )
    # Constrain the hip height to the available reach of both standing legs.
    for sign, (ankle, _, _) in contacts.items():
        lateral = pelvis + rot @ V((0.111 * sign, 0.011, 0)) - ankle
        pelvis.z = min(
            pelvis.z, ankle.z + sqrt(max(0, 0.888**2 - lateral.x**2 - lateral.y**2))
        )
    arm = rig.arm
    hip = rig.head["spine05"]
    arm.location = pelvis - rot @ hip
    arm.rotation_mode = "XYZ"
    arm.rotation_euler = (0, 0, yaw)
    key(arm, f, "location", "rotation_euler")
    lean = 0.04 + reach * 0.78 + 0.017 * grip
    for j, name in enumerate(("spine05", "spine04", "spine03", "spine02", "spine01")):
        rig.set(
            name, rx(lean * (0.6 + 0.1 * j) + breath) @ rz(-step.y * 0.18 * (j + 1) / 5)
        )
    glance = (
        0.21 * (ease((t - 4) / 0.6) - ease((t - 5.88) / 0.92))
        if kind == "stride"
        else 0.08 * sin(1.1 * t)
    )
    rig.set("neck02", rx(0.17 * reach) @ rz(glance))
    rig.set("head", rx(0.37 * reach + breath * 2) @ rz(1.5 * glance + 0.02))
    obj = V((0, -0.419, 0.350))
    if carry:
        if grade:
            platform = contact(
                grade, obj.x, obj.y, 0, half_width=0.198, toe=0.133, heel=0.133
            )
            if platform.normal[2] < 0.9999 or platform.unevenness > 0.003:
                raise ValueError("Place the case on level ground.")
            obj.z += platform.z
        obj = obj.lerp(pelvis + rot @ V((0, -0.425, 0.065)), 1 - load)
        obj.z += 0.38 * load * (1 - load)
        case.location = obj
        key(case, f, "location")
    for sign, (ankle, angle, lift) in contacts.items():
        side = ".L" if sign == 1 else ".R"
        foot = rz(angle - yaw) @ rx(0.13 * lift)
        if sign in slope:
            foot = inverse @ slope[sign] @ rot @ foot
        rig.limb(
            side,
            False,
            inverse @ (ankle - pelvis) + hip,
            (sign * (0.13 + reach * 0.48), -1, 0),
            foot,
        )
        reach_point = V(
            (sign * 0.285, -0.125 + 0.48 * step.y * sign, 0.962 + 0.04 * abs(step.y))
        )
        # Bind-frame palm offset keeps the metacarpal outside the small handle.
        hand = rx(0.96 - 0.36 * grip) @ rz(-sign * 0.39)
        if carry:
            hand = hand.slerp(rig.handle_frame(side), ease((t - 1) / 1.75))
            palm = hand @ (rig.head["finger3-1" + side] - rig.head["wrist" + side])
            target = (
                hip
                + inverse @ (obj - pelvis)
                + V((0.2477 * sign, -0.009, 0.0118))
                - palm
            )
            reach_point = reach_point.lerp(target, ease((t - 0.91) / 2.33))
        rig.limb(side, True, reach_point, (sign * 0.48, 1, -0.3), hand)
        if carry:
            rig.wrap(side, ease((t - 2.48) / 0.9))
        else:
            rig.curl(side, 0.27)


def build(root, obj, path, fps, length, spec):
    parts = read(path)
    arms = [
        o for o in parts if o.type == "ARMATURE" and o.get("cineforge_fit") == "field-1"
    ]
    if len(arms) != 1:
        raise ValueError("Use a fitted field operator with the matching bind pose")
    arm = arms[0]
    rig = Rig(arm)
    kind = obj["performance"]
    arm.parent = root
    case = case_mesh(root) if kind == "lift" else None
    if obj.get("staged_case") is not None:
        case_mesh(root).location = obj["staged_case"]
    dive = grade = None
    rig.ground_error = 0
    if kind != "swim":
        from kit import scene
        from support import static_grade

        surface = {"studio": "Contact floor", "cave": "Valley floor"}.get(
            spec["environment"]["preset"]
        )
        if not surface:
            raise ValueError("Select a walking surface with verified static support.")
        grade = static_grade(root, scene.objects[surface])
        arm["contact_surface"] = surface
    if kind == "swim":
        from immersion import Dive

        dive = Dive(arm, root, spec, fps, length)
    for f in range(length):
        t = f / fps
        rig.frame(f)
        if dive:
            dive.pose(rig, t, f)
        else:
            ground_pose(rig, kind, t, f, case, grade)
    arm["max_sole_unevenness_m"] = rig.ground_error
    arm["max_goal_residual_m"] = rig.max_error
    arm["performance"] = kind
    return ((0, 0, 0) if dive else (0, 0, 0.92)), 4.7
