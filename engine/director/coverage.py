"""Coverage proposals lower to the same editable Camera/Shot contract as Atlas."""

from engine.core.models import Camera, Graphic, Shot


def coverage(beat, entities, vertical):
    target = beat.subjects[0]
    subject = entities[target]
    env = beat.environment
    duration = beat.duration
    graphics = []
    cameras = beat.cameras
    if subject.kind == "human" and any(
        entities[k].subject in ("electric motor", "motor", "mechanical assembly")
        for k in beat.subjects
    ):
        default = [
            Camera(
                target=target,
                preset="Medium",
                position=(1.35, -4.3, 1.72),
                end_position=(0.4, -4, 1.47),
                follow=False,
                offset=(0.69, 0, 0.15),
                focal_length_mm=39,
            )
        ]
    elif subject.subject == "bearing":
        default = [
            Camera(
                target=target,
                preset="Static",
                position=(1.7, -6, 2.87),
                follow=False,
                offset=(0, 0, 1 - subject.position[2]),
                focal_length_mm=44,
            )
        ]
    elif env == "valley":
        length = 11.8 * int(subject.metadata.get("gen_cars", 3))
        d = max(23, length * 1.32) * (1.7 if vertical else 1)
        default = [
            Camera(
                target=target,
                preset="Tracking shot",
                position=(0.53 * d, -d, 8),
                end_position=(0.27 * d, -0.88 * d, 4.2),
                offset=(0, 0, 2),
                end_offset=(0, 0, 0.9),
                focal_length_mm=32,
            ),
            Camera(
                target=target,
                preset="Tracking shot",
                position=(length / 2 + 10, -10, 2.2),
                end_position=(length / 2 + 5, -13, 4.4),
                offset=(length / 2 - 3, 0, 0),
                focal_length_mm=37,
            ),
            Camera(
                target=target,
                preset="Aerial",
                position=(-0.35 * d, -d, 12),
                end_position=(-0.71 * d, -d, 19),
                offset=(0, 0, 2.2),
                focal_length_mm=31,
            ),
        ]
    elif env == "settlement":
        town = next((k for k in beat.subjects if entities[k].kind == "object"), target)
        default = [
            Camera(
                target=town,
                preset="Establishing",
                position=(9, -21, 9),
                end_position=(2, -15, 4.5),
                focal_length_mm=33,
            )
        ]
        if target != town:
            default.append(
                Camera(
                    target=town,
                    preset="Tracking shot",
                    position=(-2, -7, 2.1),
                    end_position=(12, -9, 3.1),
                    offset=(-2, -2, -0.83),
                    end_offset=(9, -2, -0.61),
                    focal_length_mm=33,
                )
            )
    elif (
        env == "space"
        and any(
            entities[k].subject in ("spacecraft", "orbiter", "space probe")
            for k in beat.subjects
        )
        and any(entities[k].subject in ("planet", "world") for k in beat.subjects)
    ):
        planet = next(
            k for k in beat.subjects if entities[k].subject in ("planet", "world")
        )
        craft = next(k for k in beat.subjects if entities[k].kind == "vehicle")
        d = 1.75 if vertical else 1
        default = [
            Camera(
                target=planet,
                preset="Dolly in",
                position=(-1, -5.1 * d, 2.2),
                end_position=(0.2, -3.7 * d, 1.28),
                focal_length_mm=41,
            ),
            Camera(
                target=craft,
                preset="Tracking shot",
                position=(0.25, -1.62 * d, 0.64),
                end_position=(-0.32, -2.25 * d, 0.42),
                focal_length_mm=47,
            ),
        ]
        graphics = [
            Graphic(
                kind="label",
                text="Illustrative orbit",
                detail="Scale and time compressed",
                end=min(4, duration),
                position=(0.05, 0.81),
            )
        ]
    elif env == "space":
        center = next((k for k in beat.subjects if not entities[k].parent), target)
        distance = 24 if vertical else 16
        default = [
            Camera(
                target=center,
                preset="Establishing",
                position=(0, -9, distance),
                end_position=(4, -7, distance),
                focal_length_mm=42,
            )
        ]
        graphics = [
            Graphic(
                kind="label",
                text="Illustrative orbits",
                detail="Scale and time compressed",
                end=duration,
                position=(0.05, 0.81),
            )
        ]
    elif subject.subject in ("electric motor", "motor", "mechanical assembly"):
        d = (
            (14 if vertical else 10)
            if any(e.action == "explode" for e in beat.events)
            else (9 if vertical else 5.4)
        )
        default = [
            Camera(
                target=target,
                preset="Wide",
                position=(3, -d, 3.6),
                end_position=(-2, -d, 2.2),
                focal_length_mm=46,
            )
        ]
        graphics = [
            Graphic(
                kind="label",
                target=part,
                text=part.title(),
                position=pos,
                start=duration * (0.13 + i * 0.15),
                end=duration * 0.93,
            )
            for i, (part, pos) in enumerate(
                [
                    ("rotor", (0.06, 0.72)),
                    ("stator", (0.42, 0.15)),
                    ("bearing", (0.76, 0.72)),
                ]
            )
        ]
    elif env in ("control_room", "laboratory"):
        middle = beat.subjects[len(beat.subjects) // 2]
        default = [
            Camera(
                target=middle,
                preset="Tracking shot",
                position=(3, -5, 2.27),
                end_position=(2.4, -4.3, 1.86),
                focal_length_mm=36,
            ),
            Camera(
                target=middle,
                preset="Medium",
                position=(1.83, -2.58, 1.97),
                end_position=(1.3, -2.4, 1.8),
                follow=False,
                offset=(0.43, 0, 0.35),
                focal_length_mm=40,
            ),
        ]
    elif env == "airport":
        # Stay on the same side of the travel axis through the reveal.
        ground = subject.position[2] < 10
        d = 106 if vertical else 62
        default = [
            Camera(
                target=target, preset="Tracking shot", position=(d * .74, -d, 6 if ground else 14),
                end_position=(d * .36, -d, 2 if ground else 6), offset=(2, 0, 1.2),
                focal_length_mm=47, lag=.08,
            ),
            Camera(
                target=target, preset="Aerial", position=(-d * .38, -d, 24),
                end_position=(-d * .55, -d, 34), offset=(2, 0, 1),
                focal_length_mm=39, lag=.08,
            ),
        ]
    elif env == "road":
        d = 16 if vertical else 10
        default = [
            Camera(
                target=target,
                preset="Tracking shot",
                position=(5, -d, 2.8),
                end_position=(1.8, -d, 1.4),
                offset=(0.64, 0, 1),
                focal_length_mm=42,
            ),
            Camera(
                target=target,
                preset="Tracking shot",
                position=(-6, -d, 3.5),
                end_position=(-4, -d, 1.8),
                offset=(0.57, 0, 1),
                focal_length_mm=41,
            ),
        ]
    elif env == "ocean":
        d = 31 if vertical else 19
        default = [
            Camera(
                target=target,
                preset="Tracking shot",
                position=(9, -d, 4.7),
                end_position=(3, -d, 2.63),
                focal_length_mm=42,
            ),
            Camera(
                target=target,
                preset="Aerial",
                position=(-10, -d, 10),
                end_position=(-7, -d, 7),
                focal_length_mm=52,
            ),
        ]
    elif env == "underwater":
        default = [
            Camera(
                target=target,
                preset="Tracking shot",
                position=(3, -4, 0.5),
                end_position=(1.6, -3.8, 1),
                focal_length_mm=44,
            )
        ]
    else:
        default = [
            Camera(target=target, preset="Orbit", focal_length_mm=38),
            Camera(target=target, preset="Dolly in", focal_length_mm=43),
        ]
    if not cameras:
        cameras = default if duration >= 5 else default[:1]
    return [
        Shot(
            id=f"cut{i}",
            camera=cam,
            start=beat.camera_times[i]
            if beat.camera_times
            else i * duration / len(cameras),
        )
        for i, cam in enumerate(cameras)
    ], graphics
