"""Author the fictional Northwell story using reusable shots and physical sets."""

from engine.core.config import ROOT
from engine.core.models import (
    Action,
    Camera,
    Character,
    Environment,
    Lighting,
    Object,
    Settings,
)
from engine.director.story import Beat, Story, direct_story
from scripts.demos import track


def shot(
    id,
    title,
    duration,
    env,
    subject,
    action,
    eye,
    end,
    aim,
    lens,
    *,
    target=None,
    aim_end=None,
    tracks=None,
    actors=None,
    actions=None,
    preset="Dolly in",
    lighting=None,
):
    asset = {
        "relief": "landform",
        "powerhouse": "station",
        "section": "lift",
        "hoist": "winding",
    }.get(env)
    objects = actors or [Object(id="setpiece", asset_id=asset)]
    cam = Camera(
        preset=preset,
        target=target or objects[0].id,
        position=eye,
        end_position=end,
        offset=aim,
        end_offset=aim_end,
        follow=bool(target),
        focal_length_mm=lens,
    )
    visual = {
        "relief": "geography",
        "powerhouse": "establishing",
        "gallery": "human",
    }.get(env, "technical")
    return Beat(
        id=id,
        seconds=duration,
        visual=visual,
        subject=subject,
        action=action,
        environment=Environment(preset=env),
        lighting=Lighting(
            preset=lighting
            or {
                "relief": "Overcast",
                "powerhouse": "Golden hour",
                "gallery": "Industrial",
            }.get(env, "Studio")
        ),
        objects=objects,
        camera=cam,
        tracks=tracks or [],
        actions=actions or [],
        purpose=title,
        continuity="Northwell / 04",
        seed=844 if env == "section" else 843 if env == "hoist" else 841,
    )


def shots():
    yield shot(
        "inlet",
        "Locate the station",
        8,
        "relief",
        "Northwell Inlet",
        "Launch follows the fjord",
        (-1.6, -4, 15),
        (1.72, -3.18, 7.88),
        (-0.86, 0, 0),
        40,
        aim_end=(1.15, 0.82, 0),
        preset="Aerial",
    )

    def wind(start, d):
        return [
            track(
                "setpiece", "spin", (0, start * 0.62, "linear"), (d, (start + d) * 0.62)
            )
        ]

    yield shot(
        "crest",
        "Reveal the hydro station",
        6,
        "powerhouse",
        "Northwell station",
        "Cross the inlet toward the lift tower",
        (-86, -132, 49),
        (-36, -101, 26),
        (0, 0, 29),
        32,
        tracks=wind(0, 6),
        preset="Establishing",
    )
    yield shot(
        "core",
        "Identify the rescue site",
        4,
        "powerhouse",
        "Lift 04",
        "Move in on the shaft",
        (38, -52, 22),
        (26, -39, 26),
        (12, 0, 27),
        41,
        tracks=wind(6, 4),
    )

    def crew(x):
        return [
            Object(id="chief", asset_id="ida", position=(x, 0, 0)),
            Object(id="second", asset_id="teo", position=(x - 0.86, 1, 0)),
        ]

    def walk(d, x):
        return [
            Action(target=k, kind="walk", start=0, end=d, distance=x)
            for k in ("chief", "second")
        ]

    yield shot(
        "dispatch",
        "Enter the pump gallery",
        5,
        "gallery",
        "Recovery team",
        "Two crew members head to lift four",
        (-3.85, -4.49, 0.47),
        (-1.89, -4.91, 0.31),
        (-0.32, 0.23, 0.06),
        43,
        target="chief",
        actors=crew(-7),
        actions=walk(5, 5.75),
        preset="Tracking shot",
    )
    yield shot(
        "crossing",
        "Reach the controls",
        4,
        "gallery",
        "Recovery team",
        "Approach the auxiliary desk",
        (-1.38, -5.64, 1.37),
        (0.55, -5.41, 1.21),
        (0.62, 0.23, 0.07),
        41,
        target="chief",
        actors=crew(-1.25),
        actions=walk(4, 4.42),
        preset="Tracking shot",
    )
    yield shot(
        "panel",
        "Inspect the lift status",
        3,
        "gallery",
        "Control desk",
        "Check the stalled cabin",
        (-1.02, -1.14, 1.03),
        (-0.74, -0.88, 0.84),
        (0.51, 0, 0.31),
        38,
        target="chief",
        actors=crew(3.17),
        actions=[
            Action(target="chief", kind="reach", start=0, end=3, blend=0.92),
            Action(target="second", kind="look", start=0, end=3),
        ],
        preset="Over shoulder",
    )

    def drive(channel, *keys):
        return track("setpiece", channel, *keys)

    yield shot(
        "cutaway",
        "Reveal the stranded cabin",
        7,
        "section",
        "Service shaft",
        "Part the casing to reveal the cabin 18 m below the landing",
        (-14, -49, 7),
        (4, -46, 3),
        (0, 0, 0),
        33,
        tracks=[drive("explode", (0, 0), (0.6, 0), (3.4, 1), (7, 1))],
        preset="Orbit",
    )
    yield shot(
        "fault",
        "Explain the stoppage",
        5,
        "hoist",
        "Primary drive A",
        "Disconnected drive leaves the drum idle",
        (-8.14, -12.1, 4.61),
        (-2.01, -10.1, 2.42),
        (-1.3, 0, 0),
        39,
        tracks=[drive("explode", (0, 1), (0.72, 1), (2.57, 0), (5, 0))],
    )
    yield shot(
        "couple",
        "Transfer to auxiliary power",
        5,
        "hoist",
        "Standby drive B",
        "Engage the second coupling and turn the winding drum",
        (7.1, -9.6, 3.36),
        (1.28, -12.42, 3.97),
        (1.46, 0, 0.03),
        41,
        tracks=[
            drive("gear", (0, 0), (0.4, 0), (2, 1), (5, 1)),
            drive("spin", (0, 0), (1.94, 0), (5, -8.7)),
        ],
    )
    yield shot(
        "ascent",
        "Bring both workers to the landing",
        7,
        "section",
        "Cabin 04",
        "Raise the cabin through the shaft",
        (6.3, -17, -8.43),
        (-4.77, -17.61, 11.09),
        (0, 0, -8.1),
        39,
        aim_end=(0, 0, 8.94),
        tracks=[drive("power", (0, -9), (0.25, -9), (6.37, 9), (7, 9))],
        preset="Tracking shot",
    )
    yield shot(
        "return",
        "Return to the inlet",
        6,
        "powerhouse",
        "Northwell station",
        "Pull away from the restored lift",
        (55, -83, 21),
        (89, -151, 54),
        (1, 0, 24),
        36,
        tracks=wind(46, 6),
        preset="Dolly out",
    )


def edit_story(scenes):
    from engine.core.models import Graphic

    def mark(kind, text, a, b, pos, detail="", target=None, to=None):
        return Graphic(
            kind=kind,
            text=text,
            start=a,
            end=b,
            position=pos,
            detail=detail,
            target=target,
            to=to,
        )

    beats = {
        "inlet": (
            "01   /   The call",
            "Geographical",
            [
                mark(
                    "title",
                    "Northwell Inlet",
                    0,
                    4.35,
                    (0.056, 0.121),
                    "A fictional rescue  /  06:12",
                ),
                mark(
                    "label",
                    "Station 04",
                    3.9,
                    8,
                    (0.706, 0.156),
                    "NORTHWELL HYDRO",
                    "plant",
                ),
                mark(
                    "label", "Rescue launch", 4.4, 7.23, (0.19, 0.74), target="launch"
                ),
            ],
        ),
        "crest": (
            "02   /   The station",
            "Investigative",
            [
                mark(
                    "title",
                    "Two workers trapped",
                    0.27,
                    5.86,
                    (0.05, 0.722),
                    "06:18  /  Service lift stopped",
                )
            ],
        ),
        "core": (
            "02   /   The station",
            "Investigative",
            [mark("label", "Lift 04", 0, 4, (0.68, 0.37), "BELOW THE CREST", "tower")],
        ),
        "dispatch": (
            "03   /   The response",
            "Investigative",
            [
                mark(
                    "label",
                    "Inside the station",
                    0.12,
                    4.58,
                    (0.051, 0.093),
                    "06:22  /  Recovery team",
                )
            ],
        ),
        "crossing": (
            "03   /   The response",
            "Investigative",
            [mark("label", "Auxiliary desk", 1.82, 4, (0.66, 0.111), target="panel")],
        ),
        "panel": (
            "03   /   The response",
            "Investigative",
            [
                mark(
                    "label",
                    "Drive A offline",
                    0.16,
                    3,
                    (0.074, 0.744),
                    "CABIN SIGNAL ACTIVE",
                    "panel",
                )
            ],
        ),
        "cutaway": (
            "04   /   The fault",
            "Engineering",
            [
                mark("label", "Landing", 2.65, 7, (0.082, 0.175), target="landing"),
                mark(
                    "measure",
                    "18 m",
                    3.16,
                    7,
                    (0.743, 0.4),
                    target="depth",
                    to="landing",
                ),
                mark(
                    "label", "Cabin 04", 3.88, 7, (0.07, 0.675), "TWO OCCUPANTS", "car"
                ),
            ],
        ),
        "fault": (
            "04   /   The fault",
            "Engineering",
            [
                mark(
                    "highlight",
                    "A   /   Main drive",
                    0.08,
                    4.86,
                    (0.07, 0.142),
                    "COUPLING OPEN",
                    "release",
                ),
                mark("label", "Drum stopped", 2.13, 5, (0.655, 0.729), target="coil"),
            ],
        ),
        "couple": (
            "05   /   Recovery",
            "Engineering",
            [
                mark(
                    "highlight",
                    "B   /   Backup drive",
                    0,
                    4.88,
                    (0.593, 0.121),
                    "TRANSFER IN PROGRESS",
                    "collar",
                ),
                mark(
                    "arrow",
                    "Power restored",
                    2.42,
                    5,
                    (0.126, 0.725),
                    target="backup",
                    to="coil",
                ),
            ],
        ),
        "ascent": (
            "05   /   Recovery",
            "Engineering",
            [
                mark("label", "Cabin rising", 0.21, 5.35, (0.086, 0.205), target="car"),
                mark("label", "Landing reached", 5.38, 7, (0.633, 0.155), target="car"),
            ],
        ),
        "return": (
            "06   /   All clear",
            "Investigative",
            [
                mark(
                    "title",
                    "Both workers safe",
                    0.3,
                    5.54,
                    (0.057, 0.715),
                    "06:31  /  Northwell Inlet",
                )
            ],
        ),
    }
    prior = None
    for s in scenes:
        chapter, style, graphics = beats[s.id]
        s.chapter = chapter
        s.style = style
        s.graphics = graphics
        s.links = [prior] if prior else []
        prior = s.id
    return scenes


def brief():
    return Story(
        fictional=True,
        id="northwell",
        name="Northwell • The last lift",
        description="Fictional rescue at a mountain hydroelectric plant.",
        category="Rescue",
        style="Investigative",
        beats=edit_story(list(shots())),
        settings=Settings.preset("Preview"),
        characters=[
            Character(
                id="ida",
                name="Ida",
                wardrobe="workwear",
                coat="#ef5924",
                helmet=True,
                skin="#c78f63",
            ),
            Character(
                id="teo",
                name="Teo",
                height=1.87,
                wardrobe="workwear",
                coat="#197278",
                helmet=True,
                skin="#986449",
            ),
        ],
    )


def build():
    return direct_story(brief())


if __name__ == "__main__":
    (ROOT / "templates/northwell/rescue.json").write_text(
        brief().model_dump_json(indent=2, exclude_defaults=True), encoding="utf-8"
    )
    (ROOT / "templates/northwell/project.json").write_text(
        build().model_dump_json(indent=2), encoding="utf-8"
    )
