"""A 30-second fictional short set on a Northwell maintenance shift."""

from engine.core.config import ROOT
from engine.core.models import Action, Character, Graphic, Object
from engine.director.story import direct_story
from scripts.demos import track
from scripts.northwell import brief, shot


def build():
    original = brief()
    source = {b.id: b for b in original.beats}
    original.id = "between-floors"
    original.name = "Between Floors"
    original.description = (
        "Fictional rescue of a lone maintenance worker trapped in a service lift."
    )
    original.characters.append(
        Character(
            id="sam",
            name="Sam",
            height=1.8,
            coat="#168783",
            wardrobe="workwear",
            helmet=True,
            skin="#af7351",
        )
    )
    worker = [Object(id="worker", asset_id="sam")]

    def action(kind, a, b, **kw):
        return Action(kind=kind, target="worker", start=a, end=b, **kw)

    def stage(channel, *keys):
        return track("set", channel, *keys)

    def mark(text, a, b, pos, detail="", kind="label", target=None, to=None):
        return Graphic(
            kind=kind,
            text=text,
            detail=detail,
            position=pos,
            start=a,
            end=b,
            target=target,
            to=to,
        )

    intro = source["core"]
    intro.graphics = [
        mark(
            "Between Floors",
            0,
            4,
            (0.056, 0.704),
            "Northwell  /  Service lift 04",
            "title",
        )
    ]
    stall = shot(
        "stall",
        "Sam rides the service lift",
        5,
        "service_lift",
        "Sam",
        "A lone maintenance worker descends. The cabin jolts to a stop.",
        (-1.03, -3.73, 1.21),
        (-0.37, -2.31, 1.37),
        (0.03, 0, 0.11),
        35,
        aim_end=(0.16, 0, 0.38),
        actors=worker,
        actions=[action("look", 0.1, 2.4, angle=18), action("look", 2.66, 5, angle=52)],
        tracks=[
            stage(
                "travel",
                (0, 0, "linear"),
                (2.35, 5.3),
                (2.6, 5.68),
                (2.73, 5.56),
                (2.94, 5.62),
                (5, 5.62),
            ),
            stage("alarm", (0, 0), (2.52, 0), (2.64, 1), (5, 1)),
        ],
        lighting="Industrial",
    )
    stall.graphics = [
        mark("Sam  /  Maintenance", 0.05, 2.43, (0.06, 0.68), "06:12  •  Descending"),
        mark("The lift stops", 2.74, 5, (0.06, 0.714), "Between landings"),
    ]
    shaft = shot(
        "shaft",
        "Locate the stranded worker",
        4,
        "section",
        "Service shaft",
        "Reveal the cabin below the landing",
        (-13, -49, 6),
        (3, -46, 3),
        (0, 0, 0),
        33,
        preset="Orbit",
        tracks=[track("setpiece", "explode", (0, 0), (1.44, 1), (4, 1))],
    )
    shaft.objects[0].asset_id = "solo_lift"
    shaft.graphics = [
        mark("Landing", 0.5, 4, (0.09, 0.18), target="landing"),
        mark(
            "18 m", 1.08, 4, (0.74, 0.36), kind="measure", target="depth", to="landing"
        ),
        mark("Sam is trapped", 1.35, 4, (0.055, 0.702), "Lift 04", target="car"),
    ]
    call = shot(
        "call",
        "Call the control room",
        4,
        "service_lift",
        "Sam",
        "Reach for the intercom and wait for an answer",
        (-0.92, -1.56, 1.60),
        (-0.48, -1.28, 1.42),
        (0.34, -0.1, 0.4),
        40,
        actors=worker,
        actions=[
            action("reach", 0.16, 3.35, blend=1.03),
            action("look", 3.35, 4, angle=11),
        ],
        tracks=[
            track(
                "worker",
                "location",
                (0, (0, 0, 0)),
                (0.93, (0, -0.114, 0)),
                (3.32, (0, -0.114, 0)),
                (4, (0, 0, 0)),
            ),
            stage("travel", (0, 5.62), (4, 5.62)),
            stage("alarm", (0, 1), (4, 1)),
        ],
        lighting="Industrial",
        preset="Over shoulder",
    )
    call.graphics = [
        mark(
            "Sam calls for help",
            0.38,
            3.96,
            (0.045, 0.77),
            "Cabin intercom",
            target="call_button",
        )
    ]
    panel = source["panel"]
    panel.graphics = [
        mark("Control room", 0.04, 3, (0.05, 0.74), "Call received  /  Lift 04")
    ]
    backup = source["couple"]
    backup.graphics = [
        mark(
            "Backup drive",
            0,
            3.16,
            (0.62, 0.138),
            "Engaging",
            kind="highlight",
            target="collar",
        ),
        mark(
            "Power restored",
            3.04,
            5,
            (0.067, 0.728),
            kind="arrow",
            target="backup",
            to="coil",
        ),
    ]
    release = shot(
        "release",
        "Back at the landing",
        5,
        "service_lift",
        "Sam",
        "The lift reaches the landing. The doors open and Sam walks out.",
        (-0.91, -3.52, 1.44),
        (2.38, -4.46, 1.20),
        (0.35, 0, 0.08),
        33,
        actors=worker,
        actions=[
            action("look", 0, 1.73, angle=17),
            action("walk", 1.84, 5, distance=3.12),
        ],
        tracks=[
            track(
                "worker",
                "location",
                (0, (0, 0, 0)),
                (1.06, (0, 0, 0)),
                (1.98, (0, 0.22, 0)),
                (5, (0, 0.22, 0)),
            ),
            stage("travel", (0, 2.6, "linear"), (0.87, 0.29), (1.17, 0), (5, 0)),
            stage("door", (0, 0), (1.12, 0), (2.14, 1), (5, 1)),
        ],
        lighting="Industrial",
        preset="Tracking shot",
    )
    release.camera.follow = True
    release.camera.end_position = (-0.12, -4.08, 1.42)
    release.graphics = [
        mark("Sam walks free", 2.82, 5, (0.052, 0.118), "06:29  /  Upper landing")
    ]
    original.beats = [intro, stall, shaft, call, panel, backup, release]
    for i, b in enumerate(original.beats):
        if b.environment.preset == "service_lift":
            b.visual = "human"
            b.seed = 916
        b.links = [original.beats[i - 1].id] if i else []
        b.chapter = (
            "The descent",
            "The descent",
            "Trapped",
            "Trapped",
            "Rescue",
            "Rescue",
            "Safe",
        )[i]
        b.style = "Engineering" if b.id in ("shaft", "couple") else "Investigative"
    return direct_story(original)


if __name__ == "__main__":
    (ROOT / "templates/between-floors.json").write_text(
        build().model_dump_json(indent=2), encoding="utf8"
    )
