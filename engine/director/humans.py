"""Portable cast and blocking for the illustrated case study."""

from math import radians
from typing import Literal

from pydantic import Field, model_validator

from engine.core.models import (
    ID,
    Action,
    Character,
    Film,
    Model,
    MotionOptions,
    Object,
    Persona,
    Project,
    Settings,
)
from engine.director.blocking import Performance
from engine.director.shots import scene, track


def cast():
    return [
        Character(
            id="iris",
            name="Iris Vale",
            height=1.8,
            coat="#454e54",
            skin="#bf906e",
            badge=False,
            persona=Persona(
                body="female",
                hair="bun",
                collection="business",
                accessories=["watch", "earrings"],
            ),
        ),
        Character(
            id="sol",
            name="Sol Reed",
            height=1.86,
            coat="#ae492a",
            skin="#955e43",
            build=1.04,
            persona=Persona(
                body="male",
                age="older adult",
                collection="rescue",
                accessories=["badge", "helmet", "watch"],
            ),
        ),
        Character(
            id="june",
            name="June Park",
            height=1.72,
            coat="#316e71",
            skin="#d7b091",
            persona=Persona(
                body="female",
                age="young adult",
                collection="medical",
                accessories=["badge"],
            ),
        ),
    ]


def case():
    point = (-8.18, -0.72, 0)
    actor = cast()[0]
    sequence = Performance("lead", point)
    sequence.heading = radians(-58)
    sequence.add("stand", 0, 1.86)
    sequence.add("turn", 1.86, 3.15, angle=58)
    sequence.add("walk", 3.16, 11.94, distance=8.58, produces=("station",))
    sequence.step_aside(-0.36, 12, 12.96)
    sequence.step_aside(0, 13, 13.94)
    sequence.add("pickup", 14, 16.76, needs=("station",), produces=("file",))
    sequence.add("carry", 16.77, 17.63, needs=("file",))
    sequence.add("sit", 17.66, 19.94, contact="chair", produces=("seated",))
    sequence.add("read", 20, 25.9, needs=("seated", "file"), blend=1.03)
    sequence.add("nod", 26, 27.6)
    actions, tracks = sequence.compile()
    tracks.append(track("set", "door", (0, 0), (5.8, 0, "ease"), (7.32, 1), (28, 1)))
    tracks.append(track("set", "wind", (0, 0.2), (13, 0.9), (28, 0.31)))
    s = scene(
        "archive",
        "The seventh file",
        28,
        "character",
        "office",
        "Low key",
        Object(
            id="lead", asset_id=actor.id, position=point, rotation=(0, 0, radians(-58))
        ),
        [
            (
                0,
                "Medium",
                (0.61, -2.32, 1.45),
                (0.72, -2.08, 1.55),
                44,
                (0.08, 0, 0.528),
            ),
            (
                2.44,
                "Wide",
                (-1.07, -4.05, 1.07),
                (-1.58, -3.86, 1.19),
                36,
                (0.28, 0, 0.04),
                {"lag": 0.068},
            ),
            (
                6.12,
                "Over shoulder",
                (-6.89, -1.57, 1.58),
                (-4.91, -1.65, 1.57),
                35,
                (0.33, 0, 0.295),
                {"follow": False, "lag": 0.1},
            ),
            (
                8.82,
                "Wide",
                (0.65, -4.25, 1.3),
                (1.27, -4.24, 1.28),
                35,
                (0.24, 0, 0.051),
                {"follow": False, "lag": 0.14},
            ),
            (
                11.97,
                "Tracking shot",
                (-1.7, -3.36, 1.34),
                (-1.19, -3.1, 1.44),
                35,
                (0.09, 0, 0.093),
                {"lag": 0.05},
            ),
            (
                14.25,
                "Detail",
                (0.31, -1.19, 1.50),
                (0.249, -1.23, 1.45),
                39,
                (0.41, 0, -0.196),
                {"end_offset": (0.387, 0, 0.29)},
            ),
            (
                16.89,
                "Medium",
                (-0.36, -3.81, 1.36),
                (-0.23, -3.74, 1.06),
                38,
                (0.07, 0, 0.048),
                {"end_offset": (-0.137, 0, -0.187)},
            ),
            (
                20.14,
                "Over shoulder",
                (-0.55, -0.611, 1.55),
                (-0.34, -0.445, 1.516),
                53,
                (0.006, -0.025, 0.056),
                {"follow": False, "aperture": 5},
            ),
            (
                23.89,
                "Close-up",
                (0.74, -1.71, 1.34),
                (0.66, -1.38, 1.3),
                45,
                (-0.18, 0, 0.161),
            ),
        ],
        tracks,
    )
    s.actions = actions
    s.continuity = "Records office / Iris Vale / file 07 / fictional"
    s.film = Film(
        rig="investigation",
        theme="investigative",
        exposure=0.53,
        kelvin=5300,
        contrast=1.09,
        shadows=0.012,
        vignette=0.204,
        glow=0.08,
    )
    return project(s, actor)


def project(s, actor):
    return Project.model_validate_json(
        Project(
            id=s.scene_id,
            name=s.title,
            characters=[actor],
            scenes=[s],
            settings=Settings.preset("Preview", fps=24, viewport=True),
        ).model_dump_json()
    )


class ScreenTest(Model):
    character: Character
    kind: Literal[
        "views",
        "portrait",
        "walk",
        "run",
        "upstairs",
        "downstairs",
        "turn",
        "wave",
        "nod",
        "point",
        "listen",
        "look_down",
        "clip",
    ] = "views"
    clip_id: ID | None = None
    motion: MotionOptions | None = None
    seconds: float = Field(3, ge=1, le=30)

    @model_validator(mode="after")
    def check(self):
        if self.kind == "clip" and not self.clip_id:
            raise ValueError("Select an animation")
        if not self.character.persona:
            raise ValueError("Select a versioned character")
        return self

    def build(self, viewport=True):
        a = self.character
        length = (
            3
            if self.kind == "views"
            else 1
            if self.kind == "portrait"
            else self.seconds
        )
        scale = a.height / 1.8
        cast_member = Object(id="lead", asset_id=a.id)
        actions = []
        if self.kind == "clip":
            cast_member.clip_id = self.clip_id
            cast_member.motion = self.motion or MotionOptions()
        elif self.kind not in ("views", "portrait"):
            actions = [
                Action(
                    target="lead",
                    kind=self.kind,
                    start=0,
                    end=length,
                    distance=length * 0.94
                    if self.kind == "walk"
                    else length * 1.92
                    if self.kind == "run"
                    else 0,
                    blend=min(length / 3, 0.47),
                )
            ]

        def camera(at, loc):
            pos = tuple(x * scale for x in loc)
            return (at, "Static", pos, pos, 46, (0, 0, -0.042 * scale))

        if self.kind == "views":
            views = [
                camera(0, (4.69, 0, 1.14)),
                camera(1, (0, -4.69, 1.14)),
                camera(2, (-4.69, 0, 1.14)),
            ]
        elif self.kind in ("run", "upstairs", "downstairs"):
            views = [camera(0, (1.11, -4.53, 1.2))]
        elif self.kind == "portrait":
            pos = (2.26 * scale, -1.1 * scale, 1.57 * scale)
            views = [(0, "Close-up", pos, pos, 50, (0, 0, 0.431 * scale))]
        else:
            views = [camera(0, (2.49, -3.88, 1.2))]
        s = scene(
            "screen-test",
            a.name + " • " + self.kind,
            length,
            "character",
            "studio",
            "Studio",
            cast_member,
            views,
            [],
            [],
        )
        s.actions = actions
        s.film = Film(
            theme="neutral", rig="product", exposure=0.51, contrast=1.06, vignette=0.14
        )
        s.continuity = a.id
        p = project(s, a)
        p.settings = Settings.preset("Preview", fps=12, viewport=viewport)
        return p
