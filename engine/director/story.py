"""Offline director. Each planned shot is a self-contained render unit."""

import re
from typing import Literal

from pydantic import Field

from engine.assets.library import dependencies
from engine.core.models import (
    ID,
    Action,
    Camera,
    Character,
    Cue,
    Direction,
    Environment,
    Graphic,
    Lighting,
    Model,
    Name,
    Object,
    Project,
    Projection,
    Scene,
    Settings,
    Source,
    Style,
    Track,
    Visual,
)


class Beat(Model):
    id: ID
    purpose: Name
    subject: Name
    action: Name
    seconds: float = Field(ge=0.1, le=1800)
    chapter: str = ""
    continuity: str = ""
    seed: int = 42
    objects: list[Object] = Field(default_factory=list)
    actions: list[Action] = Field(default_factory=list)
    tracks: list[Track] = Field(default_factory=list)
    visual: Visual | None = None
    style: Style | None = None
    asset: ID | None = None
    depth_mask: ID | None = None
    projection: Projection | None = None
    environment: Environment | None = None
    camera: Camera | None = None
    lighting: Lighting | None = None
    transition: Literal["Cut", "Fade"] = "Cut"
    sources: list[ID] = Field(default_factory=list)
    links: list[ID] = Field(default_factory=list)
    graphics: list[Graphic] = Field(default_factory=list)
    values: list[float] = Field(default_factory=list)
    route: list[tuple[float, float]] = Field(default_factory=list)


class Story(Model):
    id: ID
    name: Name
    description: str = ""
    category: str = "Documentary"
    fictional: bool = False
    style: Style = "Investigative"
    characters: list[Character] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    settings: Settings = Field(default_factory=lambda: Settings.preset("Preview"))
    beats: list[Beat] = Field(min_length=1, max_length=2000)


# Deliberately exclude archive, photographs and documents from automatic selection.
RULES = [
    ("timeline", r"timeline|chronology"),
    ("data", r"compare|comparison|statistics"),
    ("geography", r"map|route|locate"),
    ("technical", r"assembly|cutaway|gear|drive|turbine|exploded|mechanism"),
    ("vehicle", r"aircraft|airliner|plane|ship|truck|car|vehicle"),
    ("human", r"walk|worker|operator|crew|investigator|human|person"),
    ("establishing", r"factory|facility|station|exterior|establish"),
]


def choose(beat):
    if beat.visual:
        return beat.visual
    text = f"{beat.subject} {beat.action} {beat.purpose}".lower()
    for visual, pattern in RULES:
        if re.search(r"\b(" + pattern + r")s?\b", text):
            return visual
    if beat.asset:
        return "reconstruction"
    raise ValueError(
        f"{beat.id}: unsupported requirement. Specify a visual and provide the subject asset."
    )


def plan_shot(b, story):
    visual = choose(b)
    style = b.style or story.style
    media = None
    objects = []
    args = {}
    graphics = list(b.graphics)
    asset = b.asset
    env = "studio"
    motion = "Dolly in"
    template = "engineering"
    animation = "static"
    text = f"{b.subject} {b.action}".lower()
    if b.objects:
        # Authored blocking overrides automatic staging, with the same graphics and validation.
        if (
            b.asset
            or b.projection
            or b.route
            or visual in ("document", "archive", "parallax", "timeline", "data")
        ):
            raise ValueError(
                f"{b.id}: use either authored 3D objects or a single template"
            )
        if not b.environment:
            raise ValueError(f"{b.id}: select an environment for the authored objects")
        objects = b.objects
        if visual == "human":
            template = "character"
            if not any(
                o.asset_id in {"character", *[c.id for c in story.characters]}
                for o in objects
            ):
                raise ValueError("A human shot needs a character")
        if visual == "vehicle":
            template = "aircraft" if objects[0].asset_id == "aircraft" else "vehicle"
    elif b.projection:
        if visual != "parallax" or not asset:
            raise ValueError(
                "Specify parallax, a 3D subject, two image layers and a mask"
            )
        objects = [Object(id="subject", asset_id=asset)]
        args["projection"] = b.projection
    elif visual in ("document", "archive", "parallax"):
        if not asset:
            raise ValueError(f"{b.id}: supply a licensed {visual} asset")
        template = "video" if visual == "archive" else "photo"
        media = asset
        motion = "Static"
        if visual == "document" and not any(g.kind == "document" for g in graphics):
            raise ValueError("Provide the document highlight rectangle")
    elif visual in ("timeline", "data"):
        template = "title"
        motion = "Static"
        if visual == "data" and len(b.values) != 2:
            raise ValueError("Supply two comparison values")
        graphics.append(
            Graphic(
                kind="title",
                text=b.purpose,
                detail=b.subject,
                start=0,
                end=b.seconds,
                position=(0.07, 0.2),
            )
        )
        graphics.append(
            Graphic(
                kind="compare" if visual == "data" else "timeline",
                text=b.subject,
                detail=b.action,
                values=b.values,
                position=(0.08, 0.56),
                end=b.seconds,
            )
        )
    elif visual == "geography" and b.route:
        template = "route"
        media = asset or "land"
        args["route"] = b.route
        motion = "Static"
    else:
        if visual == "geography":
            if not story.fictional:
                raise ValueError(
                    "Geography requires a route and licensed map or an explicitly fictional relief"
                )
            env = "relief"
            asset = asset or "landform"
            motion = "Top down"
            if asset != "landform":
                raise ValueError("Supply a geographic route to use a map asset")
            if not b.camera:
                args["camera"] = Camera(
                    preset="Aerial",
                    position=(-1.6, -4, 15),
                    end_position=(1.72, -3.18, 7.88),
                    offset=(-0.86, 0, 0),
                    end_offset=(1.15, 0.82, 0),
                    focal_length_mm=40,
                )
        elif visual == "human":
            asset = asset or "character"
            if asset not in {"character", *[c.id for c in story.characters]}:
                raise ValueError(f"{b.id}: unknown character {asset}")
            template = "character"
            env = "gallery"
            motion = "Tracking shot"
            animation = next(
                (
                    v
                    for v in (
                        "walk",
                        "point",
                        "wave",
                        "sit",
                        "rise",
                        "look",
                        "reach",
                        "hold",
                        "turn",
                        "stand",
                    )
                    if v in b.action.lower()
                ),
                None,
            )
            if not animation:
                raise ValueError(f"{b.id}: unsupported character action {b.action}")
        elif visual == "vehicle":
            if not asset and not re.search(
                r"\b(aircraft|airliner|plane|ship|truck|car|vehicle)s?\b", text
            ):
                raise ValueError(f"{b.id}: supply a supported vehicle asset")
            asset = asset or (
                "aircraft"
                if re.search(r"aircraft|airliner|plane", text)
                else "ship"
                if "ship" in text
                else "truck"
                if "truck" in text
                else "vehicle"
            )
            if asset not in ("aircraft", "ship", "truck", "vehicle"):
                raise ValueError(
                    f"{b.id}: use reconstruction with explicit motion tracks for imported vehicles"
                )
            template = "aircraft" if asset == "aircraft" else "vehicle"
            env = (
                "airport"
                if template == "aircraft"
                else "ocean"
                if asset == "ship"
                else "road"
            )
            motion = "Tracking shot"
            animation = "drive"
            if template == "aircraft":
                if "land" in b.action.lower():
                    raise ValueError(
                        f"{b.id}: define a landing trajectory in the shot editor"
                    )
                animation = (
                    "takeoff"
                    if "take" in text
                    else "bank"
                    if "bank" in text
                    else "cruise"
                    if re.search(r"cruis|fly|flies|flight", text)
                    else "taxi"
                )
        elif visual == "establishing":
            if not asset and not story.fictional:
                raise ValueError(f"{b.id}: supply a building model for this location")
            asset = asset or "station"
            env = "powerhouse" if asset == "station" else "mountains"
            motion = "Establishing"
            if asset == "station" and not b.camera:
                args["camera"] = Camera(
                    preset=motion,
                    position=(-86, -132, 49),
                    end_position=(-36, -101, 26),
                    offset=(0, 0, 29),
                    focal_length_mm=32,
                )
        elif visual == "technical":
            if not asset and "turbine" not in text:
                raise ValueError(f"{b.id}: specify the assembly asset")
            asset = asset or "turbine"
            env = {"lift": "section", "winding": "hoist"}.get(asset, "studio")
            animation = "explode" if asset == "turbine" else "static"
            motion = "Orbit"
        else:
            if not asset:
                raise ValueError(f"{b.id}: provide a reconstruction model")
            template = "model"
            media = asset
        objects = [Object(id="subject", asset_id=asset, animation=animation)]

        def movement(channel, start, end):
            return Track(
                target="subject",
                channel=channel,
                keys=[
                    Cue(time=0, value=(start, 0, 0)),
                    Cue(time=b.seconds, value=(end, 0, 0)),
                ],
            )

        if asset == "station":
            args["tracks"] = [movement("spin", 0, 0.62 * b.seconds)]
        if asset == "lift":
            args["tracks"] = (
                [movement("power", -9, 9)]
                if "raise" in text
                else [movement("explode", 0, 1)]
            )
        if asset == "winding":
            args["tracks"] = [
                movement("gear", 0, 1),
                movement("spin", 0, -2 * b.seconds),
            ]
    if b.tracks:
        args["tracks"] = b.tracks
    if not graphics:
        graphics.append(
            Graphic(
                kind="title", text=b.subject, detail=b.purpose, end=min(4, b.seconds)
            )
        )
    if "camera" not in args:
        args["camera"] = b.camera or Camera(preset=motion)
    return Scene(
        scene_id=b.id,
        seed=b.seed,
        chapter=b.chapter,
        continuity=b.continuity,
        actions=b.actions,
        title=b.purpose,
        purpose=b.purpose,
        duration_seconds=b.seconds,
        sources=b.sources,
        transition=b.transition,
        direction=Direction(
            visual=visual,
            subject=b.subject,
            action=b.action,
            style=b.style,
            required=list(
                dict.fromkeys(
                    x
                    for x in (
                        asset,
                        media,
                        *(o.asset_id for o in objects),
                        *(o.clip_id for o in objects),
                        *(layer.clip_id for o in objects if o.motion for layer in o.motion.layers),
                        b.depth_mask,
                        *(b.projection.images if b.projection else ()),
                        b.environment.hdri if b.environment else None,
                    )
                    if x
                )
            ),
            links=b.links,
            graphics=graphics,
            fictional=story.fictional,
            depth_mask=b.depth_mask,
        ),
        template=template,
        cinematic=bool(objects),
        asset_id=media,
        objects=objects,
        environment=b.environment or Environment(preset=env),
        lighting=b.lighting
        or Lighting(
            preset={
                "Investigative": "Low key",
                "Engineering": "Studio",
                "Geographical": "Overcast",
                "Aviation": "Golden hour",
            }[style]
        ),
        **args,
    )


def direct_story(story):
    scenes = [plan_shot(b, story) for b in story.beats]
    project = Project(
        name=story.name,
        description=story.description,
        category=story.category,
        id=story.id,
        scenes=scenes,
        style=story.style,
        characters=story.characters,
        sources=story.sources,
        settings=story.settings,
    )
    dependencies(project)
    return project


def continuity(project):
    seen = {}
    warnings = {}
    for s in project.scenes:
        notes = warnings[s.scene_id] = []
        if s.direction:
            for ref in s.direction.links:
                if ref not in seen:
                    notes.append("Missing or later continuity reference " + ref)
                elif (
                    seen[ref].environment.preset == s.environment.preset
                    and s.seed != seen[ref].seed
                ):
                    notes.append("Environment seed changed since " + ref)
            if s.direction.visual == "human" and not s.direction.links:
                notes.append("Check character identity and entry position")
            if not s.direction.fictional and not s.sources:
                notes.append("No source references attached")
        seen[s.scene_id] = s
    return warnings
