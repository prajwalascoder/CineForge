"""Fitted diver. Authored recovery, propulsion and glide, with illustrative drag."""

from math import cos, pi, sin
from random import Random

from karst_layout import guide, travel
from kit import ball, cyl, key, light, line, loft, mat, pivot, scene
from mathutils import Matrix
from mathutils import Vector as V
from performance import ease, rx, ry, rz


def fixture(arm, bone):
    p = pivot("Equipment mount")
    p.parent = arm
    p.parent_type = "BONE"
    p.parent_bone = bone
    b = arm.data.bones[bone]
    p.matrix_parent_inverse = (
        b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ).inverted()
    return p


def kit(arm, root):
    steel = mat("b4b7ac", 0.83, 0.32, 27)
    rubber = mat("0c171d", rough=0.58, grain=52)
    ochre = mat("fe9929", rough=0.46)
    pack = fixture(arm, "spine02")
    for sign, side in ((-1, ".R"), (1, ".L")):
        x = sign * 0.091
        vessel = loft(
            "Breathing cylinder",
            [
                (z, r, r, x, 0.244)
                for z, r in (
                    (0.957, 0.052),
                    (0.971, 0.074),
                    (1, 0.079),
                    (1.452, 0.079),
                    (1.49, 0.061),
                    (1.51, 0.025),
                    (1.528, 0.018),
                )
            ],
            steel,
            pack,
        )
        vessel["equipment"] = "illustrative"
        for z in (1.04, 1.36, 1.422):
            cyl(
                "Cylinder strap",
                (x, 0.244, z),
                0.082,
                0.035,
                ochre if z > 1.4 else rubber,
                pack,
            )
        cyl("Hose fitting", (x, 0.244, 1.536), 0.026, 0.043, rubber, pack)
        line(
            "Flexible supply",
            [
                (x, 0.24, 1.53),
                (x * 1.55, 0.19, 1.566),
                (0.168 * sign, 0.087, 1.57),
                (0.159 * sign, -0.085, 1.5),
                (0.10 * sign, -0.189, 1.466),
                (0, -0.21, 1.54),
            ],
            0.012,
            rubber,
            pack,
        )
        foot = fixture(arm, "foot" + side)
        blade = pivot("Fin socket", (0.202 * sign, -0.14, 0.026), foot)
        blade.rotation_euler.x = pi / 2
        loft(
            "Fin blade",
            [
                (z, w, h)
                for z, w, h in (
                    (-0.08, 0.052, 0.016),
                    (0.04, 0.063, 0.023),
                    (0.15, 0.081, 0.013),
                    (0.32, 0.099, 0.009),
                    (0.46, 0.108, 0.006),
                    (0.51, 0.079, 0.004),
                )
            ],
            rubber,
            blade,
        )
        for i in (-1, 1):
            line(
                "Stiffening rail",
                [
                    (0.047 * i, 0, 0),
                    (0.076 * i, 0, 0.15),
                    (0.097 * i, 0, 0.417),
                    (0.08 * i, 0, 0.505),
                ],
                0.006,
                ochre,
                blade,
            )
    torch = light(
        "Swimmer practical",
        "SPOT",
        (0.73, -0.046, 0.067),
        "f6f6e4",
        85,
        0.056,
        (3, 0, -0.17),
    )
    torch.parent = root
    torch.data.spot_size = 1.05
    torch.data.spot_blend = 0.76
    torch.visible_glossy = False
    bounce = light(
        "Camera fill", "AREA", (-0.41, -1.13, 0.028), "bbdbe8", 44, 1.3, (0.08, 0, 0)
    )
    bounce.parent = root
    bounce.visible_glossy = False


def propulsion(fps, length):
    # Separate kick, recovery and glide intervals. Each leg has a delayed
    # recovery. Quadratic drag modulates travel, with the final distance fixed.
    result = []
    phase = 0
    speed = 0.62
    x = 0
    for f in range(length):
        t = f / fps
        cadence = 0.51 + 0.042 * sin(t * 1.94) - 0.084 * ease((t - 6.1) / 1.4)
        phase += cadence / fps
        drive = sum(
            max(0, 1 - abs((phase + u) % 1 - 0.49) / 0.165) ** 2 for u in (0, 0.5)
        )
        speed += (1.43 * drive - 0.439 * speed**2) / fps
        x += speed / fps
        result.append((phase, x))
    start = result[0][1]
    return [(ph, (x - start) / max(0.01, result[-1][1] - start)) for ph, x in result]


class Dive:
    def __init__(self, arm, root, spec, fps, length):
        self.level = spec["world"]["water_level"]
        self.root = root
        kit(arm, root)
        self.samples = propulsion(fps, length)
        self.origins = []
        self.fps = fps
        self.length = length
        wake = scene.objects["Floodline"].modifiers.new("Diver wake", "WAVE")
        wake.start_position_object = root
        wake.height = 0.036
        wake.width = 0.32
        wake.speed = 0.65 / fps
        wake.narrowness = 7
        wake.falloff_radius = 1.84
        rng = Random(74)
        self.bubbles = []
        for i in range(30):
            r = rng.uniform(0.003, 0.012)
            self.bubbles.append(
                ball(
                    "Exhalation",
                    (0, 0, 0),
                    (r, r, r * 0.78),
                    mat("99d1d6", 0.46, 0.14, glow=0.36),
                    n=10,
                )
            )

    def pose(self, rig, t, f):
        phase, u = self.samples[f]
        origin = V(travel(0.27 + 0.641 * u, self.level))
        origin.z += 0.022 * sin(t * 1.86) - 0.028
        origin.y += 0.016 * sin(phase * pi * 2)
        self.origins.append(origin)
        self.root.location = origin
        key(self.root, f, "location")
        anchor = V((0, 0, 1.148))
        orientation = (
            rz(pi / 2)
            @ ry(0.035 - 0.03 * cos(t))
            @ rx(pi / 2)
            @ rz(0.052 * sin(phase * pi * 2))
        )
        arm = rig.arm
        arm.rotation_mode = "QUATERNION"
        arm.rotation_quaternion = orientation
        arm.location = -(orientation @ anchor)
        key(arm, f, "rotation_quaternion", "location")
        rig.set("spine03", rx(-0.08 + 0.017 * sin(t * 1.74)))
        rig.set("neck01", rx(-0.34))
        rig.set("head", rx(-0.61 + 0.041 * sin(t * 2.4)) @ rz(0.085 * sin(0.92 * t)))
        for sign, side in ((1, ".L"), (-1, ".R")):
            wave = (phase + (0.5 if sign == 1 else 0)) % 1
            tuck = ease(wave / 0.34) - ease((wave - 0.362) / 0.22)
            drive = ease((wave - 0.14) / 0.29) - ease((wave - 0.43) / 0.25)
            # Upper and lower chains have separate stroke curves. Reduce the
            # amplitude as the passage approaches the submerged roof.
            amplitude = 1 - 0.42 * ease((u - 0.56) / 0.38)
            thigh = -0.037 - amplitude * 0.244 * tuck + 0.071 * drive
            shin = 0.015 + amplitude * (0.45 * tuck + 0.15 * drive)
            for num in ("01", "02"):
                rig.set("upperleg" + num + side, rx(thigh) @ ry(0.032 * sign))
                rig.set("lowerleg" + num + side, rx(shin) @ ry(0.068 * sign))
            rig.set(
                "foot" + side, rx(1.38 + shin * 0.58 - 0.16 * drive) @ rz(0.092 * sign)
            )
            if sign < 0:
                x = origin.x + 0.609 + 0.059 * cos(phase * 4.3)
                grip = V(guide(x, self.level)) + V((0, 0.0145, -0.011))
                palm = orientation.inverted() @ (grip - origin) + anchor
                hand = rx(-1.88) @ rz(0.17)
                target = palm - hand @ (
                    rig.head["finger3-1" + side] - rig.head["wrist" + side]
                )
                rig.limb(side, True, target, (-0.4, -1, -0.41), hand)
                rig.curl(side, 0.86)
            else:
                hand = rx(-1.86)
                rig.limb(
                    side,
                    True,
                    V(
                        (
                            0.31,
                            -0.171 + 0.03 * sin(t * 2.2),
                            1.831 + 0.038 * sin(t * 1.4),
                        )
                    ),
                    (0.72, -1, -0.31),
                    hand,
                )
                rig.curl(side, 0.27)
        for j, ob in enumerate(self.bubbles):
            age = (t + j * 0.023) % 2.17
            src = self.origins[max(0, f - round(age * self.fps))]
            ob.location = src + V(
                (
                    0.576 + 0.043 * cos(j + age * 6),
                    0.064 * sin(j * 2 + age * 3),
                    -0.154 + age * 0.635,
                )
            )
            size = float(age <= t and ob.location.z < self.level - 0.024)
            ob.scale = (size,) * 3
            key(ob, f, "location", "scale")
