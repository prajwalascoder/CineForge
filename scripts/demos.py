"""Compile the fictional Meridian commissioning study into editable projects."""

from engine.core.config import ROOT
from engine.core.models import (
    Action,
    Camera,
    Character,
    Cue,
    Environment,
    Lighting,
    Object,
    Project,
    Scene,
    Settings,
    Shot,
    Track,
)


def track(target, channel, *pairs):
    return Track(
        target=target,
        channel=channel,
        keys=[
            Cue(
                time=p[0],
                value=p[1] if isinstance(p[1], tuple) else (p[1], 0, 0),
                interpolation=p[2] if len(p) > 2 else "smooth",
            )
            for p in pairs
        ],
    )


def shots(target, duration, rows):
    result = []
    for index, (t, name, pos, end, lens, offset, *extras) in enumerate(rows):
        stop = rows[index + 1][0] if index + 1 < len(rows) else duration
        result.append(
            Shot(
                id=f"cut{index}",
                start=t,
                duration=stop - t,
                camera=Camera(
                    target=target,
                    preset=name,
                    position=pos,
                    end_position=end,
                    focal_length_mm=lens,
                    offset=offset,
                    **(extras[0] if extras else {}),
                ),
            )
        )
    return result


def scene(
    key, title, duration, template, env, lighting, actor, views, tracks, actions=()
):
    return Scene(
        scene_id=key,
        cinematic=True,
        template=template,
        title=title,
        asset_id=None,
        environment=Environment(preset=env),
        lighting=Lighting(preset=lighting),
        objects=[actor],
        continuity="Meridian / M-07 • fictional commissioning trial",
        shots=shots(actor.id, duration, views),
        tracks=tracks,
        actions=list(actions),
        duration_seconds=duration,
        seed=71,
    )


def turbine():
    return scene(
        "fan",
        "02 • The fan module",
        10,
        "engineering",
        "studio",
        "Studio",
        Object(id="assembly", asset_id="turbine", animation="explode"),
        [
            (0, "Dolly in", (-5.5, -3.8, 2.15), (-5.9, -1.15, 0.95), 43, (0.05, 0, 0)),
            (2.5, "Wide", (-5.9, -6.6, 2.6), (-3.8, -9.6, 3.1), 44, (0.44, 0, 0)),
            (
                5.5,
                "Close-up",
                (-1.95, -4.55, 0.71),
                (0.28, -4.3, 1.2),
                57,
                (0.32, 0, 0.12),
                {"end_offset": (1.22, 0, 0.14)},
            ),
            (7.5, "Orbit", (-3.2, -9.4, 2.75), (-5.9, -4.1, 0.62), 42, (0.39, 0, 0)),
        ],
        [
            track(
                "assembly", "explode", (0, 0), (2.5, 0), (5.35, 1), (7.5, 1), (9.85, 0)
            ),
            track("assembly", "spin", (0, 0, "linear"), (10, 8.6)),
        ],
    )


def save(key, name, scenes, characters=None):
    project = Project(
        id="meridian-" + key,
        name=name,
        category="3D production",
        scenes=scenes,
        characters=characters or [],
        settings=Settings(profile="Preview", fps=12, samples=2),
    )
    (ROOT / "templates/phase2" / f"{key}.json").write_text(
        project.model_dump_json(indent=2), encoding="utf8"
    )


def aviation():
    import math

    duration = 15
    trajectory = []
    bank = []
    for j in range(61):
        t = j / 4
        u = max(0, t - 6.2)
        turn = max(0, t - 9.8)
        pitch = 0.142 * min(1, max(0, (t - 5.1) / 2.5)) ** 1.4
        x = -210 + 47 * t + 1.52 * t * t
        z = 3.5 + 2.49 * math.sin(pitch) + 2.22 * u * u
        trajectory.append((t, (x, -1.09 * turn**2, z), "linear"))
        bank.append(
            (
                t,
                (0.41 * math.sin(min(1, turn / 6.3) * math.pi), -pitch, -0.026 * turn),
                "linear",
            )
        )
    return scene(
        "flight",
        "03 • Flight trial",
        duration,
        "aircraft",
        "airport",
        "Golden hour",
        Object(id="m07", asset_id="aircraft", animation="takeoff", color="#f8faf7"),
        [
            (0, "Tracking shot", (53, -47, 5), (22, -61, 3.6), 57, (0, 0, 0.8)),
            (3, "Close-up", (22, -28, -1.1), (17, -30, -1.52), 47, (9, 0, -0.36)),
            (5.25, "Wide", (8, -65, 4.7), (-18, -68, 3.6), 50, (0, 0, 0.65)),
            (8.5, "Low angle", (36, -54, -9), (28, -63, -12), 49, (0, 0, -0.75)),
            (11.5, "Aerial", (-45, -61, 5), (-28, -68, 6), 49, (0, 0, 0)),
        ],
        [
            track("m07", "location", *trajectory),
            track("m07", "rotation", *bank),
            track("m07", "gear", (0, 0), (8.7, 0), (10.8, 1), (15, 1)),
            track("m07", "spin", (0, 0, "linear"), (15, 32)),
            track(
                "m07",
                "power",
                (0, 0, "linear"),
                (7, 772),
                (9, 853),
                (12, 871),
                (15, 871),
            ),
        ],
    )


def office():
    return scene(
        "office",
        "01 • Dispatch",
        15,
        "character",
        "office",
        "Low key",
        Object(
            id="lead", asset_id="mara", animation="walk", position=(-7.26, -0.71, 0)
        ),
        [
            (
                0,
                "Establishing",
                (-3.47, -3.81, 1.39),
                (-2.37, -3.86, 1.17),
                37,
                (0.32, 0, 0.075),
            ),
            (
                2.75,
                "Tracking shot",
                (-1.42, -4.64, 1.04),
                (-1.11, -4.56, 1.18),
                39,
                (0.32, 0, 0.017),
            ),
            (
                3.91,
                "Medium",
                (0.35, -1.24, 1.41),
                (0.25, -1.86, 1.37),
                36,
                (0, 0, 0.346),
                {"follow": False},
            ),
            (
                6.37,
                "Wide",
                (-1.68, -4.33, 1.29),
                (-0.93, -4.42, 1.29),
                35,
                (-0.26, 0, 0.038),
                {"follow": False},
            ),
            (
                9.25,
                "Tracking shot",
                (0.43, -4.26, 1.16),
                (0.18, -3.66, 1.12),
                36,
                (-0.163, 0, 0.028),
                {"end_offset": (-0.15, 0, -0.131)},
            ),
            (
                12.25,
                "Over shoulder",
                (-1.056, -1.373, 1.465),
                (-0.736, -1.22, 1.45),
                42,
                (0.254, 0, 0.157),
                {"follow": False},
            ),
        ],
        [
            track(
                "set",
                "door",
                (0, 0),
                (3.06, 0),
                (3.87, 1),
                (6.35, 1),
                (7.66, 0),
                (15, 0),
            ),
            track(
                "lead",
                "location",
                (0, (-7.26, -0.71, 0)),
                (7.91, (-7.26, -0.71, 0)),
                (9.19, (-7.26, 0, 0)),
                (15, (-7.26, 0, 0)),
            ),
        ],
        [
            Action(target="lead", kind="walk", distance=7.66, start=0, end=7.91),
            Action(target="lead", kind="look", angle=29, start=7.91, end=9.46),
            Action(target="lead", kind="sit", start=9.46, end=11.52),
            Action(target="lead", kind="reach", start=11.75, end=14.93, blend=1.27),
        ],
    )


def lead():
    return Character(
        id="mara",
        name="Mara",
        height=1.8,
        coat="#265871",
        skin="#e6b78a",
        wardrobe="uniform",
    )


if __name__ == "__main__":
    save("A", "Meridian • Dispatch", [office()], [lead()])
    save("C", "Meridian • Fan module", [turbine()])
    save("B", "Meridian • Flight trial", [aviation()])
    save("D", "Meridian • Clearance", [office(), turbine(), aviation()], [lead()])
