"""Composable, editable single-set studies. All time values are seconds."""

from engine.core.models import Action, Character, Cue, Film, Object, Scene, Track
from engine.director.sequence import Beat, sequence


def cast(role):
    return {
        "investigator": Character(
            id="mara",
            name="Mara",
            height=1.8,
            coat="#265871",
            skin="#e6b78a",
            wardrobe="uniform",
        ),
        "engineer": Character(
            id="elio",
            name="Elio",
            height=1.85,
            coat="#345355",
            skin="#9a6645",
            build=1.06,
            wardrobe="workwear",
            helmet=True,
        ),
        "archivist": Character(
            id="sana",
            name="Sana",
            height=1.69,
            coat="#654434",
            skin="#c8987c",
            build=0.92,
            wardrobe="jacket",
            badge=False,
        ),
    }[role]


def travelling(asset="vehicle", duration=9):
    s = Scene(
        scene_id="road",
        title="Arrival",
        cinematic=True,
        template="vehicle",
        asset_id=None,
        duration_seconds=duration,
        environment={"preset": "road"},
        film=Film(theme="neutral", rig="sunset", haze=0.00075),
        objects=[Object(id="car", asset_id=asset, animation="drive", follow_path=True)],
        tracks=[
            Track(
                target="car",
                channel="location",
                keys=[
                    Cue(time=t * duration, value=(x, 0, 0), interpolation="spline")
                    for t, x in [(0, -45), (0.22, -33), (0.75, 9), (1, 18)]
                ],
            )
        ],
    )
    return sequence(
        s, [Beat("establish", "car", "Wide"), Beat("action", "car", "Tracking shot")]
    )


def tableau(name):
    if name == "vehicle":
        return travelling()
    if name in ("aircraft", "industrial", "room", "corridor", "computer", "document"):
        from scripts.phase3 import flight, office, shop

        if name == "aircraft":
            return flight()
        if name == "industrial":
            return shop()
        s = office()
        if name == "room":
            return s
        if name == "corridor":
            s.duration_seconds = 4.64
            s.actions = s.actions[:1]
            s.tracks = []
            s.shots = s.shots[:1]
            s.shots[0].duration = s.duration_seconds
        else:
            s.actions = [
                Action(kind="sit", target="lead", start=0, end=1.9, contact="chair"),
                Action(
                    kind="reach",
                    target="lead",
                    start=2,
                    end=6,
                    contact="keyboard" if name == "computer" else "document",
                    blend=1.1,
                ),
            ]
            s.duration_seconds = 6
            s.objects[0].position = (0.4, 0, 0)
            s.tracks = []
            s.shots = s.shots[-2:]
            for shot, t in zip(s.shots, (0, 2.5)):
                shot.start = t
                shot.duration = 2.5 if not t else 3.5
        return Scene.model_validate(s.model_dump())
    if name == "interaction":
        s = Scene(
            scene_id="interview",
            title="Briefing",
            cinematic=True,
            template="character",
            asset_id=None,
            duration_seconds=6,
            environment={"preset": "office"},
            film=Film(theme="investigative", rig="daylight"),
            objects=[
                Object(id="a", asset_id="mara", position=(-6, -0.65, 0)),
                Object(
                    id="b",
                    asset_id="sana",
                    position=(-4.58, -0.65, 0),
                    rotation=(0, 0, 3.14159),
                ),
            ],
            actions=[
                Action(target="a", kind="point", start=0.5, end=3.1),
                Action(target="b", kind="look", angle=15, start=2.8, end=5.9),
            ],
        )
        return sequence(
            s, [Beat("introduction", "a", "Wide"), Beat("reaction", "b", "Medium")]
        )
    from scripts.northwell import build

    return next(
        s
        for s in build().scenes
        if s.scene_id == {"engineering": "couple", "geography": "inlet"}[name]
    )
