"""Offline screenplay interpretation and explicitly configured JSON adapters."""

import json
import os
import re
from typing import Literal, get_args

import httpx
from pydantic import Field

from engine.core.models import Camera, Model, Motion, Settings, Style
from engine.core.semantic import Beat, Board, Entity, Event, Finding, Physics
from engine.director.capabilities import registry


class Brief(Model):
    mode: Literal["offline", "structured", "provider"] = "offline"
    prompt: str = Field(min_length=1, max_length=100000)
    duration: float | None = Field(None, ge=0.25, le=1800)
    style: Style = "Investigative"
    settings: Settings = Field(default_factory=lambda: Settings.preset("Preview"))


def from_provider(prompt):
    endpoint = os.getenv("CINEFORGE_DIRECTOR_URL")
    model = os.getenv("CINEFORGE_DIRECTOR_MODEL")
    if not endpoint or not model:
        raise ValueError("Set CINEFORGE_DIRECTOR_URL and CINEFORGE_DIRECTOR_MODEL")
    key = os.getenv("CINEFORGE_DIRECTOR_KEY")
    system = (
        "Produce a single JSON storyboard. Never invent sources. Use only these capabilities and this schema. "
        + json.dumps([s.model_dump() for s in registry.providers.values()])
        + json.dumps(Board.model_json_schema())
    )
    native = os.getenv("CINEFORGE_DIRECTOR_FORMAT") == "ollama"
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    }
    if native:
        payload["format"] = "json"
    else:
        payload["temperature"] = 0
    try:
        reply = httpx.post(
            endpoint,
            json=payload,
            headers={"Authorization": "Bearer " + key} if key else {},
            timeout=90,
        )
        reply.raise_for_status()
        data = reply.json()
        content = (data if native else data["choices"][0])["message"]["content"]
        board = Board.model_validate_json(content)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ValueError("Provider unavailable or invalid Board JSON") from exc
    for source in board.sources:
        source.verified = False
    return board


def duration_of(text):
    m = re.search(
        r"\b(\d+(?:\.\d+)?)\s*[- ]?\s*(seconds?|secs?|s|minutes?|min)\b",
        text,
        re.IGNORECASE,
    )
    return float(m[1]) * (60 if m[2].lower().startswith("m") else 1) if m else None


# Function words and supported directions. A recognized noun alone must never
# silently consume an unfamiliar requirement elsewhere in the same line.
VOCABULARY = set(
    """
a an the this that in of on out through while to toward towards across above from
around over between during and with inside at into for then show shows visualize
create make animate animation animated scene cinematic fictional documentary view
visualization video second seconds s sec secs minute minutes min one two three people
enter enters entering walk walks walking runs run running observe observes look looks inspects
examine inspect inspecting examines review reviewing documents document report
reports equipment point points wave waves waving nod nods control room industrial
laboratory lab drive drives driving travels traveling travelling travel along road
sails sailing sail ocean sea sunrise dawn sunset water moving moves move swims
swimming swim underwater environment survey surveys seabed dives dive fly flying
flies flight airport exploded explode explodes exploding component components
technical labels labeled labelled presented rotate rotating rotates spin spins
spinning abstract space orbits orbiting star natural satellite system planetary solar
steel drop drops falling falls camera shot shots tracking macro top down stationary
detail insert
""".split()  # noqa: SIM905
)
VOCABULARY.update(
    word
    for preset in get_args(Motion)
    for word in re.findall(r"[a-z]+", preset.casefold())
)


def natural(brief):
    chapter = ""
    rows = []
    for line in brief.prompt.splitlines():
        if line.startswith("#"):
            chapter = line[1:].strip()
        elif line.strip():
            rows.append((chapter, line.strip()))
    if not rows:
        raise ValueError("Enter a subject and an action")
    cursors = {}
    entities = {}
    beats = []
    gaps = []
    for number, (chapter, raw) in enumerate(rows, 1):
        bid = f"scene{number}"
        text = raw.casefold().replace("close up", "close-up")
        duration = (
            brief.duration / len(rows) if brief.duration else duration_of(text) or 6
        )

        def has(pattern, text=text):
            return re.search(r"\b(?:" + pattern + r")\b", text) is not None

        names = []
        for provider in registry.providers.values():
            matches = [
                name for name in provider.subjects if has(re.escape(name) + r"s?")
            ]
            if matches:
                names.append((provider, max(matches, key=len)))
        if not names:
            gaps.append(
                Finding(
                    subject=bid,
                    state="Unsupported",
                    detail="No supported subject in "
                    + raw[:120]
                    + ". Supply structured entity and capability details.",
                )
            )
            continue
        kinds = {p.id for p, _ in names}
        nouns = {
            word for spec, _ in names for term in spec.subjects for word in term.split()
        }
        unknown = (
            set(re.findall(r"[^\W\d_]+", text))
            - VOCABULARY
            - nouns
            - {w + "s" for w in nouns}
        )
        if unknown:
            gaps.append(
                Finding(
                    subject=bid,
                    state="Requires configuration",
                    detail="Unrecognized language: "
                    + ", ".join(sorted(unknown))[:240]
                    + ". Simplify this line or specify events in JSON.",
                )
            )
        for pattern, allowed in [
            ("swims?|swimming", {"marine_animal"}),
            ("walks?|walking|runs?|running|nods?|waves?|enter|review", {"atlas"}),
            ("drives?|driving|road", {"road"}),
            ("sails?|sailing|ocean|sea", {"maritime", "marine_animal", "rov"}),
            ("dives?|underwater|seabed", {"rov", "marine_animal"}),
            ("explode|exploded|exploding|components", {"fan", "motor"}),
            ("fly|flies|flying|flight", {"aerial"}),
            ("drop|drops|falls|falling", {"bearing"}),
            ("orbiting|orbits", {"planet", "star", "asteroid", "moon"}),
        ]:
            if has(pattern) and not kinds.intersection(allowed):
                gaps.append(
                    Finding(
                        subject=bid,
                        state="Requires implementation",
                        detail="The requested behavior or set is incompatible with the subject.",
                    )
                )
        inspection = kinds == {"atlas", "motor"}
        if (
            len(kinds) > 1
            and not inspection
            and not kinds <= {"planet", "star", "asteroid", "moon"}
        ):
            gaps.append(
                Finding(
                    subject=bid,
                    state="Requires configuration",
                    detail="Use separate screenplay lines or specify a shared set and positions in JSON.",
                )
            )
        if has("orbits|orbiting") and not (
            {"planet", "star"} <= kinds
            or {"planet", "moon"} <= kinds
            or {"asteroid", "star"} <= kinds
        ):
            gaps.append(
                Finding(
                    subject=bid,
                    state="Requires configuration",
                    detail="Supply both an orbiting subject and its center.",
                )
            )
        if has("verified|historical|real incident|actual event"):
            gaps.append(
                Finding(
                    subject=bid,
                    state="Requires configuration",
                    detail="Provide references and classification in a structured storyboard.",
                )
            )
        env = next(
            (
                env
                for key, env in [
                    ("map", "map"),
                    ("maritime", "ocean"),
                    ("marine_animal", "underwater"),
                    ("rov", "underwater"),
                    ("aerial", "airport"),
                    ("road", "road"),
                    ("planet", "space"),
                    ("moon", "space"),
                    ("star", "space"),
                    ("asteroid", "space"),
                ]
                if key in kinds
            ),
            "studio",
        )
        if "atlas" in kinds:
            env = (
                "laboratory"
                if has("lab|laboratory")
                else "control_room"
                if has("control room|industrial")
                else "studio"
            )
        subjects = []
        events = []
        route = []

        def event(
            actor,
            action,
            start=0,
            stop=1,
            *,
            events=events,
            duration=duration,
            bid=bid,
            **kwargs,
        ):
            events.append(
                Event(
                    id=f"{bid}_{len(events)}",
                    actor=actor,
                    action=action,
                    start=duration * start,
                    end=duration * stop,
                    **kwargs,
                )
            )

        for spec, name in names:
            kind = spec.id
            count = 1
            if kind == "atlas":
                count = (
                    3
                    if has("three|3")
                    and has(
                        "three (engineers|scientists|people)|3 (engineers|scientists|people)"
                    )
                    else 2
                    if has("scientists|engineers|humans|people")
                    else 1
                )
            for i in range(count):
                key = kind + str(i) if kind == "atlas" else kind
                subjects.append(key)
                pos = (0, 0, 0)
                parent = None
                if kind == "bearing":
                    pos = (0, 0, 1.9)
                    event(key, "drop")
                elif kind == "atlas":
                    y = (
                        -0.44 + i * 1.06
                        if env != "studio"
                        else (i - (count - 1) / 2) * 1.1
                    )
                    walk = has("walks?|walking|enter|enters|run|runs|running|entering")
                    moving = "run" if has("runs?|running") else "walk"
                    x = -1.11 if env != "studio" or inspection else 0
                    span = (
                        duration * 1.24
                        if moving == "run"
                        else min(3.6, duration * 0.57)
                    )
                    if walk and key in cursors:
                        x = cursors[key][0] + span
                    pos = (x - span if walk else x, y, 0)
                    if walk:
                        event(key, moving, 0, 0.51, destination=(x, y, 0))
                    start = 0.52 if walk else 0
                    if has("documents?|review|reports?|reviewing"):
                        if env == "studio":
                            gaps.append(
                                Finding(
                                    subject=key,
                                    state="Requires configuration",
                                    detail="Choose the laboratory or control room for desk documents.",
                                )
                            )
                        event(key, "look_down", start, 0.76)
                        start = 0.77
                    action = (
                        "wave"
                        if has("wave|waves|waving")
                        else "point"
                        if has(
                            "examine|examines|equipment|point|points|inspect|inspects|inspecting|operating"
                        )
                        else "nod"
                        if has("nod|nods")
                        else "look"
                    )
                    event(key, action, start, 1)
                    if has(
                        "sit|sits|sitting|carry|carries|pickup|picks up|opening|opens"
                    ):
                        gaps.append(
                            Finding(
                                subject=key,
                                state="Requires configuration",
                                detail="Use a calibrated office performance for contacts and seating.",
                            )
                        )
                elif kind in ("road", "maritime", "aerial", "rov"):
                    speed = {"road": 5, "maritime": 2.2, "aerial": 25, "rov": 0.53}[
                        kind
                    ]
                    height = {"aerial": 60, "rov": 1.72}.get(kind, 0)
                    distance = duration * speed
                    pos = (-distance / 2, 0, height)
                    start = cursors.get(key, pos)
                    event(
                        key,
                        {
                            "road": "drive",
                            "maritime": "sail",
                            "aerial": "fly",
                            "rov": "dive",
                        }[kind],
                        destination=(start[0] + distance, 0, height),
                    )
                elif kind in ("planet", "moon", "star", "asteroid"):
                    parent = {
                        "planet": "star",
                        "moon": "planet",
                        "asteroid": "star",
                    }.get(kind)
                    if parent not in kinds:
                        parent = None
                    pos = (
                        {
                            "planet": (3.4, 0, 0),
                            "moon": (4.65, 0, 0),
                            "asteroid": (-4.5, 0, 0),
                        }.get(kind, (0, 0, 0))
                        if parent
                        else (0, 0, 0)
                    )
                    if kind == "moon" and "star" not in kinds:
                        pos = (1.25, 0, 0) if parent else (0, 0, 0)
                    if parent:
                        event(
                            key,
                            "orbit",
                            target=parent,
                            amount=1.45 if kind == "moon" else 0.43,
                        )
                    else:
                        event(key, "rotate", amount=0.35)
                elif kind == "map":
                    route = [
                        tuple(map(float, pair))
                        for pair in re.findall(
                            r"(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)", text
                        )
                    ]
                    if len(route) < 2:
                        gaps.append(
                            Finding(
                                subject=bid,
                                state="Requires configuration",
                                detail="Give two or more map coordinates as longitude,latitude.",
                            )
                        )
                    event(key, "trace")
                elif kind == "marine_animal":
                    event(key, "swim")
                elif kind in ("motor", "fan"):
                    if inspection:
                        pos = (0.6, 0, 1.18) if env == "studio" else (0, 0.06, 1.18)
                    event(
                        key,
                        "explode"
                        if has("explode|exploded|explodes|components|exploding")
                        else "rotate",
                        amount=2.5,
                    )
                else:
                    event(key, "rotate", amount=0.58)
                entities.setdefault(
                    key,
                    Entity(
                        id=key,
                        subject=name,
                        kind=spec.kind,
                        scale=0.31 if inspection and kind == "motor" else 1,
                        position=pos,
                        parent=parent,
                        physics=Physics(mode="rigid", collision="sphere", radius=0.24)
                        if kind == "bearing"
                        else Physics(collision="disc" if kind == "atlas" else "none"),
                    ),
                )
                if events[-1].destination:
                    cursors[key] = events[-1].destination
        cameras = [
            Camera(preset=mode)
            for mode in get_args(Motion)
            if has(re.escape(mode.casefold()))
            and (mode != "Orbit" or has("orbit camera|camera orbit|orbit shot"))
        ]
        if has("tracking") and not cameras:
            cameras = [Camera(preset="Tracking shot")]
        if has("macro") and not cameras:
            cameras = [Camera(preset="Detail")]
        if has("top-down") and not cameras:
            cameras = [Camera(preset="Top down")]
        beats.append(
            Beat(
                id=bid,
                chapter=chapter,
                purpose=raw[:120],
                environment=env,
                subjects=subjects,
                events=events,
                duration=duration,
                cameras=cameras,
                route=route,
                lighting="Golden hour" if has("sunrise|dawn|sunset") else "Studio",
            )
        )
    if not beats or gaps:
        return None, gaps
    return Board(
        objective=rows[0][1][:120],
        entities=list(entities.values()),
        beats=beats,
        style=brief.style,
        classification="Fictional"
        if "fictional" in brief.prompt.lower()
        else "Illustrative",
    ), []


def interpret(brief):
    if brief.mode == "structured":
        return Board.model_validate_json(brief.prompt), []
    if brief.mode == "provider":
        return from_provider(brief.prompt), []
    return natural(brief)
