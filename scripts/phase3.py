"""Three original motion and lighting studies using the shared stage."""

from math import pi, sin

from engine.core.config import ROOT
from engine.core.models import Film, Object, Project, Render, Settings
from scripts.demos import aviation, lead, scene, track


def flight():
    s = aviation()
    s.duration_seconds = 12
    s.film = Film(
        theme="aviation",
        rig="airfield",
        haze=0.00093,
        clouds=0.68,
        exposure=-0.32,
        kelvin=5750,
        contrast=1.11,
        vignette=0.14,
        glow=0.06,
    )
    s.title = "First light"
    s.objects[0].color = "#e7ecea"
    keys = []
    for i in range(49):
        t = i / 4
        turn = max(0, t - 7.4)
        lift = max(0, t - 4.65)
        u = min(1, max(0, (t - 3.2) / 2.5))
        pitch = 0.157 * u * u * (3 - 2 * u)
        keys.append(
            (
                t,
                (
                    -210 + 46 * t + 1.66 * t * t,
                    -1.32 * turn**2,
                    round(3.5 + 2.49 * sin(pitch) + 1.63 * lift**2, 12),
                ),
                (round(sin(pi * turn / 6) * 0.385, 12), -pitch, -0.033 * turn),
            )
        )
    s.tracks = [
        track("m07", ch, *[(k[0], k[j], "spline") for k in keys])
        for j, ch in enumerate(("location", "rotation"), 1)
    ]
    s.tracks.extend(
        [
            track("m07", "gear", (0, 0), (6.55, 0, "ease"), (8.7, 1), (12, 1)),
            track("m07", "spin", (0, 0, "linear"), (12, 36)),
            track(
                "m07",
                "power",
                (0, 0, "spline"),
                (5, 575, "spline"),
                (7, 680),
                (12, 680),
            ),
        ]
    )
    from scripts.demos import shots

    s.shots = shots(
        "m07",
        12,
        [
            (
                0,
                "Tracking shot",
                (53, -47, 5.6),
                (27, -59, 3.1),
                54,
                (1.95, 0, 0.82),
                {"lag": 0.035, "control": (43, -57, 3)},
            ),
            (
                3.5,
                "Wide",
                (14, -67, 3.9),
                (-12, -68, 3.8),
                51,
                (3, 0, 0.93),
                {"lag": 0.04},
            ),
            (
                7.75,
                "Aerial",
                (-48, -63, 9),
                (-29, -69, 4),
                50,
                (3.6, 0, 0.45),
                {"lag": 0.04, "control": (-39, -66, 16)},
            ),
        ],
    )
    return s


def shop():
    s = scene(
        "rotor",
        "Alignment",
        5,
        "engineering",
        "industrial",
        "Industrial",
        Object(
            id="assembly",
            asset_id="turbine",
            animation="explode",
            position=(0, 0, 1.66),
        ),
        [
            (
                0,
                "Dolly in",
                (-5.7, -3.85, 3.46),
                (-5.94, -2.71, 2.38),
                46,
                (0.16, 0, 0.02),
                {"follow": False, "aperture": 3.2},
            ),
            (
                2.12,
                "Wide",
                (-5.74, -7.52, 3.32),
                (-3.94, -8.69, 2.27),
                43,
                (0.38, 0, -0.07),
                {"follow": False, "aperture": 4},
            ),
        ],
        [
            track("assembly", "explode", (0, 0), (1.6, 0, "ease"), (4.73, 1), (5, 1)),
            track("assembly", "spin", (0, 0, "spline"), (2, 2.65, "spline"), (5, 4.3)),
        ],
    )
    s.seed = 84
    s.film = Film(
        theme="engineering",
        rig="factory",
        exposure=0.44,
        kelvin=5700,
        contrast=1.09,
        vignette=0.19,
        glow=0.12,
    )
    return s


def make(k, proof=False):
    s = {"B": flight, "C": shop, "A": office}[k]()
    p = Project(
        id="study-" + k,
        name=s.title,
        category="Illustrative film",
        scenes=[s],
        characters=[lead()] if k == "A" else [],
        settings=Settings.preset(
            "720p" if proof else "Preview",
            samples=8 if proof else 2,
            fps=24,
            viewport=not proof,
        ),
    )
    return Project.model_validate_json(p.model_dump_json())


def office():
    from engine.director.blocking import Performance

    point = (-8.18, -0.77, 0)
    cast = Performance("lead", point)
    cast.add("walk", 0.12, 4.64, distance=4.61, produces=("at door",), gait="normal")
    cast.add("reach", 4.68, 6.42, contact="handle", needs=("at door",), blend=0.69)
    cast.add(
        "walk",
        6.96,
        11.39,
        distance=3.97,
        gait="deliberate",
        needs=("opened",),
        produces=("at desk",),
    )
    cast.add("look", 11.47, 12.54, angle=24)
    cast.step_aside(-0.385, 12.6, 13.53)
    cast.step_aside(0, 13.56, 14.49)
    cast.add(
        "sit", 14.52, 16.35, contact="chair", needs=("at desk",), produces=("seated",)
    )
    cast.add("reach", 16.42, 20.96, contact="mouse", blend=1.23, needs=("seated",))
    actions, tracks = cast.compile()
    s = scene(
        "records",
        "After hours",
        21,
        "character",
        "office",
        "Low key",
        Object(id="lead", asset_id="mara", position=point),
        [
            (
                0,
                "Establishing",
                (-3.41, -3.73, 1.39),
                (-1.93, -3.66, 1.26),
                36,
                (0.38, 0, 0.058),
                {"lag": 0.08, "aperture": 4},
            ),
            (
                3.33,
                "Medium",
                (-1.48, -2.45, 1.38),
                (-1.16, -2.22, 1.22),
                42,
                (0.34, 0, 0.349),
                {"aperture": 4, "lag": 0.06},
            ),
            (
                5.04,
                "Detail",
                (-3.94, -1.92, 1.35),
                (-3.69, -1.87, 1.29),
                49,
                (0.439, -0.27, 0.233),
                {"follow": False, "aperture": 4.8, "end_offset": (0.59, -0.28, 0.244)},
            ),
            (
                6.38,
                "Over shoulder",
                (-5.81, -1.57, 1.62),
                (-4.85, -1.15, 1.49),
                36,
                (0.23, 0, 0.23),
                {"follow": False, "lag": 0.1},
            ),
            (
                8.45,
                "Wide",
                (0.22, -4.04, 1.15),
                (1.27, -4.36, 1.38),
                33,
                (0.17, 0, 0.036),
                {"follow": False, "lag": 0.13},
            ),
            (
                11.43,
                "Tracking shot",
                (-1.84, -3.52, 1.48),
                (-1.07, -3.73, 1.28),
                37,
                (0.03, 0, 0.13),
                {"lag": 0.11, "aperture": 4},
            ),
            (
                14.47,
                "Medium",
                (-0.51, -3.82, 1.16),
                (-0.37, -3.54, 1),
                38,
                (-0.14, 0, 0.024),
                {"end_offset": (-0.06, 0, -0.17), "aperture": 4},
            ),
            (
                17.02,
                "Over shoulder",
                (-0.941, -1.245, 1.425),
                (-0.47, -0.941, 1.35),
                43,
                (0.386, -0.06, 0.061),
                {"follow": False, "aperture": 5, "lag": 0.082},
            ),
        ],
        tracks,
    )
    s.actions = actions
    s.film = Film(
        rig="investigation",
        theme="investigative",
        exposure=0.55,
        kelvin=5350,
        contrast=1.08,
        shadows=0.014,
        glow=0.08,
        vignette=0.175,
    )
    return s


if __name__ == "__main__":
    import sys

    output = ROOT / "templates/phase3"
    output.mkdir(exist_ok=True)
    for k in sys.argv[1:] or "ABC":
        p = make(k)
        (output / f"{k}.json").write_text(p.model_dump_json(indent=2))
        i = {"A": 436, "B": 161, "C": 20}[k]
        proof = Render(project=make(k, True), first=i, last=i)
        (output / f"{k}-proof.json").write_text(proof.model_dump_json(indent=2))
