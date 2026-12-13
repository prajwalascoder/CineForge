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
                position=(1.7, -6, 1.4),
                follow=False,
                offset=(0, 0, 1 - subject.position[2]),
                focal_length_mm=44,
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
        d = 14 if vertical else 10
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
        Shot(id=f"cut{i}", camera=cam, start=i * duration / len(cameras))
        for i, cam in enumerate(cameras)
    ], graphics
