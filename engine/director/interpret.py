"""Offline screenplay interpretation and explicitly configured JSON adapters."""

import json
import os
import re
from typing import Literal, get_args

import httpx
from pydantic import Field

from engine.core.modelling import WorldRequest
from engine.core.models import Camera, Light, Model, Motion, Settings, Style, Swell
from engine.core.semantic import Beat, Board, Entity, Event, Finding, Physics
from engine.director.capabilities import registry
from engine.director.screenplay import layout


class Brief(Model):
    preview_denoise: bool = True
    world: WorldRequest | None = Field(None, exclude_if=lambda v: v is None)
    mode: Literal["offline", "structured", "provider"] = "offline"
    prompt: str = Field(min_length=1, max_length=100000)
    duration: float | None = Field(None, ge=0.25, le=1800)
    style: Style = "Investigative"
    overrides: list[Literal["profile", "vertical", "fps", "style"]] = Field(
        default_factory=list
    )
    quality: Literal["auto", "native", "cycles", "production"] = "auto"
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


# Function words and supported directions. A recognized noun alone must never
# silently consume an unfamiliar requirement elsewhere in the same line.
VOCABULARY = set(
    """
sequence illuminated detailed detail rocky side medieval pathways pathway environmental details
cutaway cutaways explanation modern mountain mountains valley train panel panels
rings ringed gas giant cars slots floors storey floor houses windows snowy rain snow dust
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
detail insert office passenger clouds cloud above mechanical assembly separating separates
separate showing d realistic materials atmospheric lighting smooth movements movement genuine
yellow searchlights searchlight descending descends descend discovering discovery discovers
discover sunken using final revealing reveal reveals scale wide close up four five six scenes
film of sunset fog misty slow slowly dusk lights research deep below tracking aircraft
investigative engineering geographical aviation style visual format output requirements
resolution frame rate fps aspect ratio x p k mp duration total no narration slideshow
use silent effects camera angles light overhead by through as it follows now
golden hour daylight underwater portrait landscape horizontal vertical authentic animated
analyzes reveal include includes do not add animation wide shot documentary length without settings export camera cut opens starts ends visuals realistic looks speed
""".split()  # noqa: SIM905
)
VOCABULARY.update(
    word
    for preset in (*get_args(Motion), *get_args(Light))
    for word in re.findall(r"[a-z]+", preset.casefold())
)


def camera_directions(text):
    presets = []
    for mode in get_args(Motion):
        if mode == "Orbit" and not re.search(
            r"orbit (?:camera|shot)|camera:? orbit", text
        ):
            continue
        match = re.search(r"\b" + re.escape(mode.casefold()) + r"\b", text)
        if match and not (mode == "Close-up" and "extreme close-up" in text):
            presets.append((match.start(), mode))
    if presets:
        return [Camera(preset=name) for _, name in sorted(presets)]
    for pattern, mode in [
        ("tracking", "Tracking shot"),
        ("macro", "Detail"),
        ("top-down|overhead", "Top down"),
        ("stationary", "Static"),
    ]:
        if re.search(r"\b(?:" + pattern + r")\b", text):
            return [Camera(preset=mode)]
    return []


def natural(brief):
    rows, intro, meta = layout(brief)
    context = (intro + " " + meta).casefold()
    cursors = {}
    entities = {}
    beats = []
    gaps = []

    nouns = {
        word
        for spec in registry.providers.values()
        for term in spec.subjects
        for word in term.split()
    }

    def unknown_words(line):
        return (
            set(re.findall(r"[^\W\d_]+", line))
            - VOCABULARY
            - nouns
            - {w + "s" for w in nouns}
        )

    other = unknown_words(context)
    if re.search(r"\b(?:yellow|searchlights?)\b", context) and not re.search(
        r"\b(submarine|research submersible)\b", brief.prompt, re.IGNORECASE
    ):
        other.add("yellow paint or searchlights require a survey submarine")
    if other:
        gaps.append(
            Finding(
                subject="Instructions",
                state="Unsupported",
                detail="Unrecognized instructions: " + ", ".join(sorted(other))[:240],
            )
        )
    for number, row in enumerate(rows, 1):
        chapter, raw, duration = row.chapter, row.text, row.duration
        bid = f"scene{number}"
        text = raw.casefold().replace("close up", "close-up")

        def has(pattern, text=text):
            return re.search(r"\b(?:" + pattern + r")\b", text) is not None

        names = []
        for provider in registry.providers.values():
            matches = [
                name for name in provider.subjects if has(re.escape(name) + r"s?")
            ]
            if matches:
                names.append((provider, max(matches, key=len)))
        if has("cars") and not has("car|automobile"):
            names = [pair for pair in names if pair[0].id != "automobile"]
        if has("research submersible"):
            names = [pair for pair in names if pair[0].id != "rov"]
        if not names and beats and has("wide|close-up|tracking|dolly|camera|reveal"):
            names = [
                (registry.providers[k.rstrip("0123456789")], entities[k].subject)
                for k in beats[-1].subjects
                if not k.startswith("atlas") or k == "atlas0"
            ]
        if (
            any(spec.id == "wreck" for spec, _ in names)
            and "submarine" in entities
            and not any(spec.id == "submarine" for spec, _ in names)
        ):
            names.insert(
                0, (registry.providers["submarine"], entities["submarine"].subject)
            )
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
        unknown = unknown_words(text)
        if "maritime" in kinds:
            unknown -= {
                "rough",
                "calm",
                "conditions",
                "swell",
                "wake",
                "windy",
                "waves",
                "choppy",
            }
            if has("calm") and has("rough|choppy|windy"):
                gaps.append(
                    Finding(
                        subject=bid,
                        state="Requires configuration",
                        detail="Choose one sea state per scene.",
                    )
                )
        if "aerial" in kinds and has("taxi|taxis|taxiing"):
            unknown -= {"taxi", "taxiing", "taxis", "runway", "apron"}
            if has("flies|flying|clouds?|climbs?|landing"):
                gaps.append(Finding(
                    subject=bid, state="Requires configuration",
                    detail="Separate taxi and flight actions and supply a continuous takeoff path.",
                ))
        if "motor" in kinds and has("explain|operates|works"):
            unknown -= {"explain", "how", "operates", "works"}
        if unknown:
            gaps.append(
                Finding(
                    subject=bid,
                    state="Requires configuration",
                    detail="Unrecognized language: "
                    + ", ".join(sorted(unknown))[:240]
                    + ". Simplify the description or choose another supported action.",
                )
            )
        for pattern, allowed in [
            ("cars|windows", {"train"}),
            ("slots|cutaways?", {"motor"}),
            ("rocky|rings|ringed|gas giant", {"planet"}),
            ("panels?", {"spacecraft"}),
            ("pathways?|floors?|houses|storey", {"settlement"}),
            ("swims?|swimming", {"marine_animal"}),
            ("walks?|walking|runs?|running|nods?|waves?|enter|review", {"atlas"}),
            ("drives?|driving", {"road", "automobile", "train"}),
            ("road", {"road", "automobile"}),
            ("sails?|sailing|ocean|sea", {"maritime", "marine_animal", "rov"}),
            (
                "dives?|underwater|seabed",
                {"rov", "marine_animal", "submarine", "wreck"},
            ),
            (
                "explode|exploded|exploding|components|separates?|separating",
                {"fan", "motor"},
            ),
            ("fly|flies|flying|flight", {"aerial", "spacecraft"}),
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
            and not kinds <= {"submarine", "wreck"}
            and not kinds <= {"planet", "star", "asteroid", "moon", "spacecraft"}
            and not kinds <= {"settlement", "atlas"}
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
                    ("submarine", "underwater"),
                    ("wreck", "underwater"),
                    ("aerial", "airport"),
                    ("road", "road"),
                    ("automobile", "road"),
                    ("train", "valley"),
                    ("settlement", "settlement"),
                    ("spacecraft", "space"),
                    ("planet", "space"),
                    ("moon", "space"),
                    ("star", "space"),
                    ("asteroid", "space"),
                ]
                if key in kinds
            ),
            "studio",
        )
        if "atlas" in kinds and "settlement" not in kinds:
            env = (
                "laboratory"
                if has("lab|laboratory")
                else "office"
                if has("office")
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
                    if has("scientists|engineers|humans|people|inhabitants|villagers")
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
                    walk = has(
                        "walks?|walking|enter|enters|run|runs|running|entering"
                    ) or (env == "settlement" and has("moving"))
                    moving = "run" if has("runs?|running") else "walk"
                    x = -1.11 if env != "studio" or inspection else 0
                    span = (
                        duration * 1.24
                        if moving == "run"
                        else min(3.6, duration * 0.57)
                    )
                    if env == "settlement":
                        span = min(duration * (0.92 + i * 0.07), 24)
                        x = span * 0.5 - i * 1.8
                    if walk and key in cursors:
                        x = cursors[key][0] + span
                    pos = (x - span if walk else x, y, 0)
                    if walk:
                        event(
                            key,
                            moving,
                            0,
                            0.94 if env == "settlement" else 0.51,
                            destination=(x, y, 0),
                        )
                    start = (0.95 if env == "settlement" else 0.52) if walk else 0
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
                elif kind == "train":
                    travel = duration * 6
                    pos = (-travel / 2, 0, 0.25)
                    start = cursors.get(key, pos)
                    event(key, "drive", destination=(start[0] + travel, 0, 0.25))
                elif kind == "spacecraft":
                    center = 3.4 if "planet" in kinds and "star" in kinds else 0
                    pos = (center - 1.32, -1.06, 0.22)
                    start = cursors.get(key, pos)
                    event(key, "fly", destination=(start[0] + 2.64, -0.94, 0.53))
                elif kind == "settlement":
                    event(key, "inspect")
                elif kind == "submarine":
                    pos = (-6, 0, 5.6 if has("descending|descend|descends") else 2.1)
                    start = cursors.get(key, pos)
                    event(
                        key,
                        "dive",
                        destination=(
                            min(
                                0.7,
                                start[0]
                                + duration * (0.64 if "wreck" not in kinds else 0.34),
                            ),
                            0,
                            2.1 if "wreck" not in kinds else 1.85,
                        ),
                    )
                elif kind == "wreck":
                    pos = (7.5, 2.6, 0.1)
                elif kind in ("road", "automobile", "maritime", "aerial", "rov"):
                    speed = {
                        "road": 5,
                        "automobile": 7,
                        "maritime": 2.2,
                        "aerial": 25,
                        "rov": 0.53,
                    }[kind]
                    height = {"aerial": 790 if has("clouds?") else 60, "rov": 1.72}.get(
                        kind, 0
                    )
                    if kind == "aerial" and has("taxi|taxis|taxiing"):
                        height = 3.525
                        speed = 8
                    distance = duration * speed
                    pos = (-distance / 2, 0, height)
                    start = cursors.get(key, pos)
                    event(
                        key,
                        {
                            "road": "drive",
                            "automobile": "drive",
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
                        if has(
                            "explode|exploded|explodes|components|exploding|separates?|separating"
                        )
                        else "rotate",
                        amount=2.5,
                    )
                else:
                    event(key, "rotate", amount=0.58)
                metadata = {}
                if kind == "planet" and has("rocky") and has("gas giant"):
                    gaps.append(
                        Finding(
                            subject=key,
                            state="Requires configuration",
                            detail="Choose a rocky planet or gas giant.",
                        )
                    )
                if kind == "planet":
                    if has("rocky"):
                        metadata["gen_rocky"] = "1"
                    if has("rings|ringed"):
                        metadata["gen_rings"] = "1"
                if kind == "motor" and has(
                    "cutaways?|sectioned|explain|operates|works"
                ):
                    metadata["gen_cutaway"] = "1"
                if (
                    kind == "settlement"
                    and name in ("stone building", "stone house")
                    and not has("buildings|houses|village|settlement")
                ):
                    metadata["gen_houses"] = "1"
                for attr in {
                    "train": ["cars", "windows"],
                    "spacecraft": ["panels"],
                    "motor": ["slots"],
                    "settlement": ["floors", "houses"],
                }.get(kind, []):
                    m = re.search(r"\b(\d+)\s+" + attr + r"\b", text)
                    if m:
                        metadata["gen_" + attr] = m[1]
                if key in entities and any(
                    entities[key].metadata.get(k) != v for k, v in metadata.items()
                ):
                    gaps.append(
                        Finding(
                            subject=key,
                            state="Requires configuration",
                            detail="Generator settings conflict across shots. Use separate entity IDs.",
                        )
                    )
                entities.setdefault(
                    key,
                    Entity(
                        id=key,
                        subject=name,
                        kind=spec.kind,
                        material="#ffbd16" if kind == "submarine" else "#839fae",
                        metadata=metadata,
                        scale=0.078
                        if kind == "spacecraft" and "planet" in kinds
                        else 0.31
                        if inspection and kind == "motor"
                        else 1,
                        position=pos,
                        parent=parent,
                        physics=Physics(mode="rigid", collision="sphere", radius=0.24)
                        if kind == "bearing"
                        else Physics(collision="disc" if kind == "atlas" else "none"),
                    ),
                )
                if events and events[-1].actor == key and events[-1].destination:
                    cursors[key] = events[-1].destination
        if has("yellow|searchlights?") and "submarine" not in kinds:
            gaps.append(
                Finding(
                    subject=bid,
                    state="Unsupported",
                    detail="Searchlights and yellow paint require the survey submarine.",
                )
            )
        cameras = camera_directions(text) or camera_directions(meta.casefold())
        if (
            "wreck" in kinds
            and "submarine" in kinds
            and has("descending|descends|descend")
            and not cameras
        ):
            cameras = [
                Camera(
                    target="submarine",
                    preset="Tracking shot",
                    position=(3, -8, 1.6),
                    end_position=(-3, -7, 1.5),
                    focal_length_mm=38,
                ),
                Camera(
                    target="wreck",
                    preset="Wide",
                    position=(-12, -16, 6),
                    end_position=(-7, -20, 5),
                    offset=(-2, 0, 0),
                    focal_length_mm=38,
                ),
            ]
        if "wreck" in kinds and (not cameras or cameras[0].preset == "Wide"):
            wide = has("wide|scale") or bool(cameras and cameras[0].preset == "Wide")
            d = 1.6 if brief.settings.vertical else 1
            cameras = [
                Camera(
                    target="wreck",
                    preset="Wide" if wide else "Dolly out",
                    position=(-12, -19 * d, 6) if wide else (-12.7, -6 * d, 3.3),
                    focal_length_mm=37 if wide else 43,
                    end_position=(-6, -25 * d, 8) if wide else (-10.3, -9 * d, 3.75),
                    offset=(-2.4, -0.7, 0) if wide else (-6, -1.8, 0),
                    end_offset=(-1.1, -0.5, 0) if wide else (-4, -1, 0),
                )
            ]
        if "submarine" in kinds and not cameras:
            cameras = [
                Camera(
                    target="submarine",
                    preset="Tracking shot",
                    position=(4.5, -7, 0.9),
                    offset=(0.4, 0, -0.54),
                    end_offset=(0.36, 0, 0.36),
                    end_position=(1, -6, 1.7),
                    focal_length_mm=41,
                )
            ]
        if env == "office" and not cameras:
            cameras = [
                Camera(
                    target=subjects[0],
                    preset="Tracking shot",
                    position=(0.72, -3.2, 1.45),
                    end_position=(0.35, -3.2, 1.35),
                    focal_length_mm=30,
                )
            ]
        if "aerial" in kinds and has("clouds?") and not cameras:
            cameras = [
                Camera(
                    target=subjects[0],
                    preset="Tracking shot",
                    position=(36, -59, 18),
                    end_position=(5, -55, 24),
                    focal_length_mm=41,
                )
            ]
        light_text = text + " " + context
        if has("medieval") and env != "settlement":
            gaps.append(
                Finding(
                    subject=bid,
                    state="Requires configuration",
                    detail="Medieval construction requires a settlement.",
                )
            )
        if has("mountain|mountains|valley") and env != "valley":
            gaps.append(
                Finding(
                    subject=bid,
                    state="Requires configuration",
                    detail="Choose a compatible mountain valley subject.",
                )
            )
        requested_light = next(
            (
                name
                for name in get_args(Light)
                if re.search(
                    r"\b" + re.escape(name.casefold()) + r"\b",
                    text + " " + meta.casefold(),
                )
                and (name != "Industrial" or "industrial lighting" in light_text)
            ),
            None,
        )
        beats.append(
            Beat(
                id=bid,
                chapter=chapter,
                purpose=raw[:120],
                ocean=(
                    Swell(height=1.36, wind=15, roughness=0.39)
                    if has("rough|choppy|windy")
                    else Swell(height=0.15, wind=2, roughness=0.16)
                    if has("calm")
                    else None
                )
                if env == "ocean"
                else None,
                environment=env,
                subjects=subjects,
                events=events,
                duration=duration,
                cameras=cameras,
                route=route,
                time_of_day="sunrise"
                if env not in ("underwater", "space")
                and re.search(r"\b(sunrise|dawn)\b", light_text)
                else None,
                lighting=requested_light
                or (
                    "Golden hour"
                    if env not in ("underwater", "space")
                    and re.search(r"\b(sunrise|dawn|sunset|golden hour)\b", light_text)
                    else "Overcast"
                    if env == "ocean" and has("rough|rain|windy|choppy")
                    else "Cool dusk"
                    if env == "underwater" or has("dusk")
                    else "Daylight"
                    if has("daylight") or env in ("settlement", "valley")
                    else "Studio"
                ),
                weather=next(w for w in ("rain", "snow", "dust") if has(w))
                if has("rain|snow|dust")
                else "snow"
                if has("snowy")
                else "clouds"
                if has("clouds?")
                else "fog"
                if re.search(r"\b(fog|misty)\b", text + " " + meta.casefold())
                else "clear",
            )
        )
    for spec in registry.providers.values():
        if spec.id == "rov" and "research submersible" in context:
            continue
        if any(
            re.search(r"\b" + re.escape(term) + r"s?\b", context)
            for term in spec.subjects
        ) and not any(k.rstrip("0123456789") == spec.id for k in entities):
            gaps.append(
                Finding(
                    subject=spec.id,
                    state="Unsupported",
                    detail="Requested in the summary but absent from scene descriptions. Add a scene for "
                    + spec.subjects[0]
                    + ".",
                )
            )
    if not beats:
        return None, gaps
    return Board(
        objective=(intro if intro and len(intro) <= 120 else rows[0].text)[:120],
        entities=list(entities.values()),
        beats=beats,
        style=brief.style,
        classification="Fictional"
        if "fictional" in brief.prompt.lower()
        else "Illustrative",
    ), gaps


def interpret(brief):
    if brief.mode == "structured":
        return Board.model_validate_json(
            brief.prompt.removeprefix(chr(96) * 3 + "json").strip(chr(96) + " \n")
        ), []
    if brief.mode == "provider":
        return from_provider(brief.prompt), []
    from engine.assets.modelling import world_board

    from engine.director.transit import travel_board

    board = travel_board(brief) or world_board(brief)
    return (board, []) if board else natural(brief)
