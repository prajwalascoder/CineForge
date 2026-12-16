"""Portable planning input. All times are seconds, positions metres, rotations radians."""

from typing import Literal

from pydantic import Field, model_validator

from engine.core.modelling import WorldRequest
from engine.core.models import (
    ID,
    Camera,
    Color,
    Contact,
    Light,
    Model,
    Name,
    Source,
    Style,
    Swell,
    Track,
    Vec,
    WaterEntry,
)

Kind = Literal[
    "human",
    "animal",
    "vehicle",
    "machine",
    "object",
    "environment",
    "scientific",
    "abstract",
]
Anchor = Literal[
    "grip",
    "seat",
    "handle",
    "desk",
    "tool",
    "document",
    "control",
    "joint",
    "attachment",
    "surface",
]
Status = Literal[
    "Available", "Experimental", "Partial", "Requires assets", "Unsupported", "Planned"
]
Readiness = Literal[
    "Ready",
    "Requires asset",
    "Requires configuration",
    "Requires implementation",
    "Unsupported",
]


class Physics(Model):
    contact_material: Contact | None = Field(None, exclude_if=lambda v: v is None)
    wave_response: float | None = Field(
        None, ge=0, le=1, exclude_if=lambda v: v is None
    )
    dimensions: Vec | None = Field(None, exclude_if=lambda v: v is None)
    density: float | None = Field(None, gt=0, le=100000, exclude_if=lambda v: v is None)
    center_of_mass: Vec = Field((0, 0, 0), exclude_if=lambda v: not any(v))
    angular_velocity: Vec = Field((0, 0, 0), exclude_if=lambda v: not any(v))
    acceleration: Vec = Field((0, 0, 0), exclude_if=lambda v: not any(v))

    @model_validator(mode="after")
    def geometry(self):
        if self.dimensions and min(self.dimensions) <= 0:
            raise ValueError("Dimensions must be positive in metres")
        return self

    mode: ID = "kinematic"
    mass: float = Field(1, gt=0, le=100000)
    radius: float = Field(0.3, gt=0, le=100)
    collision: Literal["none", "disc", "box", "sphere"] = "none"
    velocity: Vec = (0, 0, 0)


class Entity(Model):
    id: ID
    kind: Kind
    subject: Name
    geometry: ID | None = None
    material: Color = "#839fae"
    position: Vec = (0, 0, 0)
    rotation: Vec = (0, 0, 0)
    scale: float = Field(1, gt=0, le=100)
    skeleton: ID | None = None
    tracks: list[Track] = Field(default_factory=list)
    physics: Physics = Physics()
    behavior: ID = "idle"
    anchors: dict[Anchor, Vec] = Field(default_factory=dict)
    parent: ID | None = None
    dependencies: list[ID] = Field(default_factory=list)
    lod: Literal["auto", "proxy", "full"] = "auto"
    metadata: dict[Name, Name] = Field(default_factory=dict)
    version: int = Field(1, ge=1)


class Event(Model):
    id: ID
    actor: ID
    recipient: ID | None = None
    action: ID
    start: float = Field(0, ge=0)
    end: float = Field(gt=0)
    target: ID | None = None
    anchor: Anchor | None = None
    after: list[ID] = Field(default_factory=list)
    destination: Vec | None = None
    amount: float = Field(1, ge=-500, le=500)


class Beat(Model):
    ocean: Swell | None = Field(None, exclude_if=lambda v: v is None)
    camera_times: list[float] = Field(
        default_factory=list, max_length=64, exclude_if=lambda v: not v
    )
    water_entry: WaterEntry | None = Field(None, exclude_if=lambda v: v is None)
    id: ID
    chapter: str = ""
    purpose: Name
    environment: ID
    duration: float = Field(ge=0.25, le=1800)
    subjects: list[ID] = Field(min_length=1, max_length=64)
    events: list[Event] = Field(default_factory=list, max_length=1024)
    cameras: list[Camera] = Field(default_factory=list, max_length=64)
    lighting: Light = "Studio"
    time_of_day: Literal["day", "sunrise", "sunset", "night"] | None = None
    weather: ID = "clear"
    obstacles: list[tuple[float, float, float, float]] = Field(
        default_factory=list, max_length=64
    )
    route: list[tuple[float, float]] = Field(default_factory=list, max_length=500)
    seed: int = Field(42, ge=0, le=2147483647)

    @model_validator(mode="after")
    def timeline(self):
        if len(set(self.subjects)) != len(self.subjects) or len(
            {e.id for e in self.events}
        ) != len(self.events):
            raise ValueError("Duplicate subjects or events")
        for event in self.events:
            if event.recipient and event.recipient not in self.subjects:
                raise ValueError("Missing recipient")
            if not 0 <= event.start < event.end <= self.duration:
                raise ValueError(f"Outside beat: {event.id}")
            if (
                event.actor not in self.subjects
                or event.target
                and event.target not in self.subjects
            ):
                raise ValueError("Event requires visible entities")
        if self.ocean and self.environment != "ocean":
            raise ValueError("Wave parameters require the ocean environment")
        times = self.camera_times
        entry = self.water_entry
        if entry and (
            self.environment != "estuary"
            or entry.target not in self.subjects
            or entry.time >= self.duration
        ):
            raise ValueError(
                "Water entry requires a visible subject and a time within an estuary beat"
            )
        if times and (
            len(times) != len(self.cameras)
            or times != sorted(set(times))
            or times[0] != 0
            or times[-1] >= self.duration
        ):
            raise ValueError(
                "Camera times must match cameras, begin at zero and increase within the beat"
            )
        if any(c.target and c.target not in self.subjects for c in self.cameras):
            raise ValueError("Camera target missing from beat")
        return self


class Board(Model):
    world: WorldRequest | None = Field(None, exclude_if=lambda v: v is None)
    objective: Name
    entities: list[Entity] = Field(min_length=1, max_length=1000)
    beats: list[Beat] = Field(min_length=1, max_length=1000)
    classification: Literal[
        "Fictional", "Illustrative", "Reconstruction", "Verified event"
    ] = "Illustrative"
    sources: list[Source] = Field(default_factory=list)
    style: Style = "Investigative"

    @model_validator(mode="after")
    def validate_graph(self):
        parents = {e.id: e.parent for e in self.entities}
        if len(parents) != len(self.entities) or len({b.id for b in self.beats}) != len(
            self.beats
        ):
            raise ValueError("Duplicate identity")
        for entity in self.entities:
            seen = set()
            key = entity.id
            while key:
                if key not in parents or key in seen:
                    raise ValueError("Missing parent or parent cycle")
                seen.add(key)
                key = parents[key]
            if any(t.target != entity.id for t in entity.tracks):
                raise ValueError("Entity track belongs to another subject")
        for beat in self.beats:
            if set(beat.subjects) - parents.keys():
                raise ValueError("Unknown entity")
            if any(
                parents[k] and parents[k] not in beat.subjects for k in beat.subjects
            ):
                raise ValueError("Parent must share the shot")
        return self


class Finding(Model):
    subject: Name
    state: Readiness
    detail: str


class Capability(Model):
    id: ID
    kind: Kind
    subjects: tuple[Name, ...]
    actions: tuple[ID, ...]
    assets: tuple[ID, ...]
    parameters: tuple[ID, ...] = ("position", "scale")
    dependencies: tuple[Name, ...] = ("Blender",)
    rules: tuple[Name, ...] = ("Validate animation bounds and asset checksums",)
    limits: Name
    status: Status
