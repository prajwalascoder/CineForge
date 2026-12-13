from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

ID = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")]
Name = Annotated[str, Field(min_length=1, max_length=120)]
Vec = tuple[float, float, float]
Color = Annotated[str, Field(pattern="^#[0-9a-fA-F]{6}$")]
Motion = Literal[
    "Tracking shot",
    "Dolly in",
    "Dolly out",
    "Pan left",
    "Pan right",
    "Static",
    "Orbit",
    "Aerial",
    "Close-up",
    "Establishing",
    "Wide",
    "Medium",
    "Low angle",
    "Top down",
    "Over shoulder",
]
Light = Literal[
    "Golden hour",
    "Daylight",
    "Cool dusk",
    "Low key",
    "Overcast",
    "Moonlight",
    "Studio",
    "Industrial",
    "Hangar",
    "Volumetric",
    "Night exterior",
]


def uid():
    return uuid4().hex


class Model(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        str_strip_whitespace=True,
        str_max_length=200000,
    )
    schema_version: Literal["1.0"] = "1.0"


class Source(Model):
    id: ID = Field(default_factory=uid)
    citation: Name
    reference: str
    verified: bool = False


class Character(Model):
    id: ID = Field(default_factory=uid)
    name: Name
    height: float = Field(1.78, ge=1, le=2.5)
    coat: Color = "#3c5368"
    skin: Color = "#ba9477"
    hat: bool = False
    build: float = Field(1, ge=0.75, le=1.35)
    wardrobe: Literal["jacket", "uniform", "workwear"] = "jacket"
    helmet: bool = False
    badge: bool = True


class Asset(Model):
    id: ID
    name: Name
    category: Literal[
        "photo", "model", "animation", "audio", "video", "map", "graphic", "texture"
    ]
    license: Name
    source: Name
    checksum: str
    commercial_use: Literal["allowed", "restricted", "unknown"] = "unknown"
    textures: list[str] = []
    bones: list[str] = []
    up_axis: Literal["AUTO", "Y", "Z"] = "AUTO"
    missing: list[str] = []
    location: str
    thumbnail: str | None = None
    dimensions: list[float] = []
    scale: float = 1
    orientation: Vec = (0, 0, 0)
    rig: str = ""
    materials: list[str] = []
    animations: list[str] = []
    tags: list[str] = []
    dependencies: list[ID] = []
    version: int = 1
    duration: float = 0
    peaks: list[float] = []


class Cue(Model):
    time: float = Field(ge=0, le=1800)
    value: Vec
    interpolation: Literal["linear", "smooth", "hold"] = "smooth"


class Track(Model):
    target: ID
    channel: Literal[
        "location",
        "rotation",
        "gear",
        "power",
        "explode",
        "spin",
        "light",
        "door",
        "wind",
    ]
    keys: list[Cue] = Field(min_length=2, max_length=4096)


class Action(Model):
    target: ID
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    kind: Literal[
        "stand", "walk", "sit", "rise", "turn", "look", "reach", "point", "hold", "wave"
    ]
    distance: float = Field(0, ge=0, le=300)
    angle: float = Field(0, ge=-360, le=360)
    blend: float = Field(0.35, ge=0, le=4)


class Object(Model):
    id: ID = Field(default_factory=uid)
    asset_id: ID
    clip_id: ID | None = Field(None, exclude_if=lambda v: v is None)
    position: Vec = (0, 0, 0)
    rotation: Vec = (0, 0, 0)
    scale: float = Field(1, gt=0, le=1000)
    animation: Literal[
        "static",
        "walk",
        "run",
        "wave",
        "cruise",
        "bank",
        "taxi",
        "orbit",
        "drive",
        "takeoff",
        "explode",
        "sit",
        "stand",
        "rise",
        "turn",
        "look",
        "reach",
        "point",
        "hold",
    ] = "static"
    color: Color = "#dce6f2"
    roughness: float = Field(0.38, ge=0, le=1)
    metallic: float = Field(0.12, ge=0, le=1)


class Camera(Model):
    preset: Motion = "Tracking shot"
    focal_length_mm: int = Field(50, ge=18, le=120)
    target: ID | None = None
    position: Vec | None = None
    end_position: Vec | None = None
    offset: Vec = (0, 0, 0)
    end_offset: Vec | None = None
    follow: bool = True
    focus_distance: float | None = Field(None, gt=0)
    aperture: float = Field(0, ge=0, le=32)
    shake: float = Field(0, ge=0, le=1)


class Shot(Model):
    id: ID = Field(default_factory=uid)
    start: float = Field(ge=0)
    duration: float | None = Field(None, gt=0)
    camera: Camera


class Lighting(Model):
    preset: Light = "Golden hour"
    intensity: int = Field(100, ge=10, le=180)


class Environment(Model):
    preset: Literal[
        "mountains",
        "airport",
        "studio",
        "office",
        "road",
        "ocean",
        "corridor",
        "hangar",
        "industrial",
        "desert",
        "tunnel",
        "residential",
    ] = "mountains"
    hdri: ID | None = None
    weather: Literal["clear", "clouds", "fog"] = "clear"
    time_of_day: Literal["day", "sunset", "night"] = "sunset"


class Scene(Model):
    scene_id: ID = Field(default_factory=uid)
    title: Name
    chapter: str = ""
    duration_seconds: float = Field(8, ge=0.1, le=1800)
    narration: str = ""
    purpose: str = ""
    historical_context: str = ""
    sources: list[ID] = []
    classification: Literal[
        "Illustrative", "Reconstruction", "Speculative", "Verified event"
    ] = "Illustrative"
    template: Literal[
        "photo",
        "aircraft",
        "character",
        "vehicle",
        "model",
        "route",
        "title",
        "video",
        "chart",
        "engineering",
    ] = "photo"
    asset_id: ID | None = "alpine"
    voice: ID | None = None
    trim: float = Field(0, ge=0, le=7200)
    media_offset: float = Field(0, ge=0, le=7200)
    environment: Environment = Environment()
    objects: list[Object] = []
    cinematic: bool = False
    continuity: str = ""
    actions: list[Action] = []
    tracks: list[Track] = []
    camera: Camera = Camera()
    shots: list[Shot] = []
    lighting: Lighting = Lighting()
    overlay: Annotated[str, Field(max_length=300)] = ""
    transition: Literal["Cut", "Fade"] = "Cut"
    seed: int = Field(42, ge=0, le=2147483647)
    route: list[tuple[float, float]] = []
    chart: Literal["Bars", "Line", "Counter"] = "Bars"
    values: list[Annotated[float, Field(ge=0, le=1000000000)]] = Field(
        default_factory=list, max_length=12
    )
    labels: list[Annotated[str, Field(max_length=16)]] = Field(
        default_factory=list, max_length=12
    )
    theme: Literal["Midnight", "Paper", "Blueprint"] = "Midnight"

    @model_validator(mode="after")
    def check(self):
        if self.template == "chart" and (
            not self.values or (self.labels and len(self.values) != len(self.labels))
        ):
            raise ValueError("Supply chart values and one label per value")
        if self.template in ("photo", "video", "model") and not self.asset_id:
            raise ValueError("Choose a media asset")
        if self.template == "route" and (
            len(self.route) < 2
            or any(abs(x) > 180 or abs(y) > 90 for x, y in self.route)
        ):
            raise ValueError("Route requires at least two longitude, latitude pairs")
        if self.cinematic and not self.objects:
            subject = {
                "character": ("character", "stand"),
                "aircraft": ("aircraft", "taxi"),
                "vehicle": ("vehicle", "drive"),
                "model": (self.asset_id, "static"),
                "engineering": ("turbine", "explode"),
            }.get(self.template)
            if subject:
                self.objects = [
                    Object(id="subject", asset_id=subject[0], animation=subject[1])
                ]
        if (
            self.cinematic
            and "asset_id" not in self.model_fields_set
            and self.template != "model"
        ):
            self.asset_id = None
        ids = {o.id for o in self.objects}
        if "set" in ids:
            raise ValueError("set is reserved for the environment")
        if any(o.clip_id for o in self.objects) and not self.cinematic:
            raise ValueError("BVH clips require cinematic mode")
        if self.cinematic and (
            self.template
            not in ("character", "aircraft", "engineering", "model", "vehicle")
            or not ids
        ):
            raise ValueError("A cinematic scene needs a 3D template and subject")
        if self.template == "engineering" and not self.cinematic:
            raise ValueError("Use cinematic mode for engineering")
        if not self.cinematic and (self.actions or self.tracks):
            raise ValueError("Enable cinematic mode for motion tracks")
        channels = set()
        for tr in self.tracks:
            if tr.target not in ids | {"set"}:
                raise ValueError("Unknown animation target")
            if (tr.target == "set") != (tr.channel in ("light", "door", "wind")):
                raise ValueError("Channel cannot drive this target")
            key = (tr.target, tr.channel)
            if key in channels:
                raise ValueError("Duplicate motion track")
            channels.add(key)
            times = [k.time for k in tr.keys]
            if times != sorted(set(times)) or times[-1] > self.duration_seconds:
                raise ValueError("Invalid key times")
        ends = {}
        for a in self.actions:
            if (
                a.target not in ids
                or a.start < ends.get(a.target, 0)
                or not a.start < a.end <= self.duration_seconds
            ):
                raise ValueError("Unknown actor or overlapping/out of range action")
            ends[a.target] = a.end
        for i, shot in enumerate(self.shots):
            stop = (
                self.shots[i + 1].start
                if i + 1 < len(self.shots)
                else self.duration_seconds
            )
            if (
                shot.duration is not None
                and abs(shot.start + shot.duration - stop) > 1e-6
            ):
                raise ValueError("Shot duration conflicts with cuts")
        starts = [s.start for s in self.shots]
        if starts != sorted(set(starts)) or (
            starts and starts[-1] >= self.duration_seconds
        ):
            raise ValueError("Shot start times must increase within scene")
        if len({o.id for o in self.objects}) != len(self.objects):
            raise ValueError("Duplicate object ID")
        for cam in [self.camera] + [s.camera for s in self.shots]:
            if cam.target and cam.target not in {o.id for o in self.objects}:
                raise ValueError("Camera target is missing")
        return self


class Timeline(Model):
    music: ID | None = None
    voice_gain: float = Field(1, ge=0, le=2)
    music_gain: float = Field(0.35, ge=0, le=2)
    duck: bool = True
    denoise: bool = False
    normalize: bool = True


class Settings(Model):
    profile: Literal["Preview", "720p", "1080p", "1440p", "4K"] = "1080p"
    fps: Literal[12, 24, 30] = 24
    vertical: bool = False
    samples: int = Field(4, ge=1, le=1024)
    backend: Literal["CPU", "GPU", "EEVEE"] = "CPU"
    subtitles: bool = False
    motion_blur: bool = False
    lod: Literal["auto", "proxy", "full"] = "auto"

    @classmethod
    def preset(cls, profile, **overrides):
        defaults = {
            "profile": profile,
            "fps": 12 if profile == "Preview" else 24,
            "samples": {"Preview": 2, "720p": 8, "1080p": 32, "1440p": 48, "4K": 64}[
                profile
            ],
        }
        return cls(**{**defaults, **overrides})

    @property
    def size(self):
        w, h = {
            "Preview": (640, 360),
            "720p": (1280, 720),
            "1080p": (1920, 1080),
            "1440p": (2560, 1440),
            "4K": (3840, 2160),
        }[self.profile]
        return (h, w) if self.vertical else (w, h)


class Project(Model):
    id: ID = Field(default_factory=uid)
    name: Name
    description: str = ""
    category: str = "Aviation"
    script: str = ""
    notes: str = ""
    sources: list[Source] = []
    characters: list[Character] = []
    timeline: Timeline = Timeline()
    scenes: list[Scene] = Field(min_length=1, max_length=2000)
    settings: Settings = Settings()
    revision: int = 0

    @model_validator(mode="after")
    def check(self):
        for keys in [
            [s.scene_id for s in self.scenes],
            [s.id for s in self.sources],
            [c.id for c in self.characters],
        ]:
            if len(keys) != len(set(keys)):
                raise ValueError("IDs must be unique")
        verified = {s.id for s in self.sources if s.verified and s.reference}
        for scene in self.scenes:
            if scene.cinematic:
                cuts = [round(sh.start * self.settings.fps) for sh in scene.shots]
                if (
                    len(set(cuts)) != len(cuts)
                    or cuts
                    and cuts[-1]
                    >= int(scene.duration_seconds * self.settings.fps + 0.5)
                ):
                    raise ValueError("Shots must occupy distinct frames")
                actors = {
                    o.id
                    for o in scene.objects
                    if o.asset_id in {"character", *[c.id for c in self.characters]}
                }
                if any(a.target not in actors for a in scene.actions):
                    raise ValueError("Action requires a character")
                if any(
                    o.clip_id
                    and (
                        o.id not in actors
                        or any(a.target == o.id for a in scene.actions)
                    )
                    for o in scene.objects
                ):
                    raise ValueError(
                        "Use one BVH clip or procedural actions on a character"
                    )
            if set(scene.sources) - {s.id for s in self.sources}:
                raise ValueError("Unknown reference")
            if scene.classification == "Verified event" and not verified.intersection(
                scene.sources
            ):
                raise ValueError(
                    "Add and verify a source before marking an event verified"
                )
        return self


class Render(Model):
    project: Project
    scene_id: ID | None = None
    first: int = Field(0, ge=0)
    last: int | None = Field(None, ge=0)
