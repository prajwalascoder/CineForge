from typing import Annotated, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from engine.core.modelling import WorldPlan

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
    "POV",
    "Crane",
    "Detail",
    "Extreme close-up",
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


class Persona(Model):
    version: int = Field(1, ge=1)
    body: Literal["female", "male", "neutral"] = "neutral"
    age: Literal["young adult", "adult", "older adult"] = "adult"
    skeleton: Literal["Atlas-1"] = "Atlas-1"
    hair: Literal["none", "swept", "bun"] = "swept"
    hair_color: Color = "#38261f"
    trousers: Color = "#242d38"
    collection: Literal[
        "casual",
        "formal",
        "business",
        "industrial",
        "aviation",
        "medical",
        "rescue",
        "jacket",
    ] = "business"
    accessories: list[Literal["watch", "earrings", "badge", "helmet"]] = ["watch"]
    compatibility: tuple[str, ...] = ("Atlas-1", "Meridian", "mapped FK")
    dependencies: tuple[ID, ...] = ("atlas-body", "atlas-tailoring")
    source: Name = "CineForge original Atlas patterns"
    licence: Name = "Original project geometry"


class ClipPlayback(Model):
    action: Name | None = None
    start: float = Field(0, ge=0)
    stop: float | None = Field(None, gt=0)
    speed: float = Field(1, ge=0.1, le=4)
    loop: bool = False
    blend: float = Field(0.18, ge=0, le=3)
    in_place: bool = False
    mapping: dict[Name, Name] = {}

    @model_validator(mode="after")
    def valid(self):
        if self.stop is not None and self.stop <= self.start:
            raise ValueError("Motion trim is empty")
        if len(set(self.mapping.values())) != len(self.mapping):
            raise ValueError("Duplicate target bone")
        return self


class MotionLayer(ClipPlayback):
    """A full-body handoff or a bounded upper-body override. Time is in seconds."""
    clip_id: ID
    at: float = Field(ge=0, lt=1800)
    body: Literal["full", "upper"] = "full"
    duration: float | None = Field(None, gt=0, le=1800)
    fade: float = Field(0.15, ge=0, le=3)

    @model_validator(mode="after")
    def valid_layer(self):
        if self.body == "upper":
            if self.duration is None or self.duration < 2 * self.fade:
                raise ValueError("Allow time for both upper-body fades inside its duration.")
        elif self.duration is not None or self.at <= 0:
            raise ValueError("A full-body handoff starts after time zero and runs until the next handoff or shot end.")
        return self


class MotionOptions(ClipPlayback):
    category: Literal["locomotion", "gesture", "performance", "idle"] = "performance"
    layers: list[MotionLayer] = Field(default_factory=list, max_length=8, exclude_if=lambda x: not x)


class Character(Model):
    persona: Persona | None = Field(None, exclude_if=lambda v: v is None)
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


AssetTier = Literal["placeholder", "proxy", "background", "midground", "hero", "closeup", "unrated"]
ProductionClass = Literal["placeholder", "preview", "candidate", "approved", "rejected"]
AssetOrigin = Literal["local", "licensed", "scan", "reconstruction"]


class QualityReview(Model):
    redistribution: Literal["allowed", "restricted", "unknown"] = "unknown"
    attribution: str = Field("", max_length=1000)
    approved: bool = False
    period: str = ""
    purpose: str = ""
    quality: AssetTier
    material_quality: Name
    rig_quality: Name


class Generation(Model):
    """A baked static instance, distinct from the recipe and from approval."""

    generator: ID
    version: int = Field(ge=1)
    parameters: dict[ID, int]
    color: Color
    references: list[ID] = Field(max_length=12)
    provenance: list[str]
    attempts: int = Field(ge=1, le=2)
    warnings: list[str]
    repairs: list[str]
    open_edges: int = Field(ge=0)
    previous: ID | None = None
    lineage: ID


class Asset(Model):
    # Tier approval permits illustrative reuse. Production review is separate.
    production_class: ProductionClass = "preview"
    origin: AssetOrigin = "local"
    production_note: str = Field("", max_length=2000)
    reviewed_checksum: str = ""
    skin_audit: dict[str, int | float | str | bool] = Field(
        default_factory=dict, exclude_if=lambda x: not x
    )
    shape_keys: list[str] = Field(default_factory=list, exclude_if=lambda x: not x)
    generation: Generation | None = Field(None, exclude_if=lambda v: v is None)
    redistribution: Literal["allowed", "restricted", "unknown"] = "unknown"
    geometry_issues: list[str] = []
    uv_status: Literal["unchecked", "valid", "missing", "degenerate"] = "unchecked"
    approved: bool = False
    period: str = ""
    purpose: str = ""
    attribution: str = ""
    normal_map: bool = False
    normalized_dimensions: list[float] = []
    skeleton: str = ""
    hierarchy: dict[str, str] = {}
    bone_axes: dict[str, Vec] = {}
    rig_issues: list[str] = []
    clip_seconds: dict[str, float] = {}
    quality_score: int = 0
    suggested_quality: str = ""
    processing_seconds: float = 0
    quality: AssetTier = (
        "unrated"
    )
    polygons: int = Field(0, ge=0)
    texture_sizes: dict[str, tuple[int, int]] = {}
    material_quality: str = "unrated"
    rig_quality: str = "unrated"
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
    interpolation: Literal["linear", "smooth", "hold", "spline", "ease"] = "smooth"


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
        "travel",
        "alarm",
    ]
    keys: list[Cue] = Field(min_length=2, max_length=4096)


class Action(Model):
    contact: (
        Literal["handle", "keyboard", "mouse", "chair", "document"] | Vec | None
    ) = Field(None, exclude_if=lambda x: x is None)
    gait: Literal["deliberate", "normal", "brisk"] | None = Field(
        None, exclude_if=lambda x: x is None
    )
    target: ID
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    kind: Literal[
        "stand",
        "run",
        "upstairs",
        "downstairs",
        "walk",
        "sit",
        "rise",
        "turn",
        "look",
        "reach",
        "point",
        "hold",
        "wave",
        "pickup",
        "read",
        "nod",
        "listen",
        "type",
        "carry",
        "look_down",
    ]
    distance: float = Field(0, ge=0, le=300)
    angle: float = Field(0, ge=-360, le=360)
    blend: float = Field(0.35, ge=0, le=4)


class Gesture(Model):
    target: ID
    kind: Literal["nod", "listen", "look_down", "wave", "point"]
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    blend: float = Field(0.35, gt=0, le=2)
    strength: float = Field(1, gt=0, le=1)


class Grip(Model):
    actor: ID
    hand: Literal["L", "R"] = "R"
    offset: Vec = (0, 0, -0.1)
    rotation: Vec = (0, 0, 0)


class Contact(Model):
    friction: float = Field(0.5, ge=0, le=1)
    restitution: float = Field(0.81, ge=0, le=1)
    linear_damping: float = Field(0.04, ge=0, le=1)
    angular_damping: float = Field(0.1, ge=0, le=1)


class Swell(Model):
    # Metres, seconds, degrees counterclockwise from +X. Fictional design values.
    height: float = Field(0.48, ge=0.02, le=1.8)
    direction: float = Field(32, ge=-360, le=360)
    depth: float = Field(35, ge=4, le=10000)
    current: tuple[float, float] = (0.18, 0.03)
    wind: float = Field(6, ge=0, le=30)
    roughness: float = Field(0.27, ge=0.04, le=1)
    color: Color = "#19526a"

    @model_validator(mode="after")
    def bounded(self):
        if any(abs(v) > 4 for v in self.current):
            raise ValueError("Water current exceeds the illustrative range of 4 m/s")
        return self


class Simulation(Model):
    start: float = Field(ge=0, le=1800000)
    modules: list[ID] = Field(max_length=32)
    accuracy: Literal["A", "B"]
    assumptions: list[str]
    ocean: Swell | None = None


class Object(Model):
    interaction: Literal["roller", "guide", "seated"] | None = Field(
        None, exclude_if=lambda v: v is None
    )
    staged_case: Vec | None = Field(None, exclude_if=lambda v: v is None)
    performance: Literal["inspect", "stride", "lift", "swim"] | None = Field(
        None, exclude_if=lambda v: v is None
    )
    contact_material: Contact | None = Field(None, exclude_if=lambda v: v is None)
    wave_response: float | None = Field(
        None, ge=0, le=1, exclude_if=lambda v: v is None
    )
    travel_m: float = Field(0, ge=0, exclude_if=lambda v: v == 0)

    parameters: dict[ID, int] = Field(default_factory=dict, exclude_if=lambda v: not v)

    @model_validator(mode="after")
    def check_generator(self):
        from engine.renderer.stage.recipes import RECIPES

        if self.staged_case is not None and self.performance != "stride":
            raise ValueError("A staged case requires a fitted approach.")
        if self.parameters:
            if self.asset_id not in RECIPES:
                raise ValueError("Unsupported generator")
            RECIPES[self.asset_id].validate(self.parameters)
        return self

    mass_kg: float | None = Field(None, gt=0, le=100000, exclude_if=lambda x: x is None)
    motion: MotionOptions | None = Field(None, exclude_if=lambda v: v is None)
    follow_path: bool = Field(False, exclude_if=lambda x: not x)
    grip: Grip | None = Field(None, exclude_if=lambda x: x is None)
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
    sensor_mm: float = Field(36, ge=8, le=80, exclude_if=lambda v: v == 36)
    lag: float = Field(0, ge=0, le=1, exclude_if=lambda x: x == 0)
    control: Vec | None = Field(None, exclude_if=lambda x: x is None)
    compose: bool = Field(False, exclude_if=lambda x: not x)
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


class WaterEntry(Model):
    """First contact of an animated object with a horizontal free surface."""

    target: ID
    time: float = Field(ge=0, le=1800)
    beam: float = Field(gt=0, le=100)


class Environment(Model):
    water_entry: WaterEntry | None = Field(None, exclude_if=lambda v: v is None)

    preset: Literal[
        "concourse",
        "sorting",
        "cabin",
        "chartroom",
        "boulevard",
        "cave",
        "district",
        "exhibit",
        "space",
        "underwater",
        "laboratory",
        "control_room",
        "valley",
        "settlement",
        "mountains",
        "airport",
        "studio",
        "office",
        "road",
        "ocean",
        "estuary",
        "corridor",
        "hangar",
        "industrial",
        "desert",
        "tunnel",
        "residential",
        "relief",
        "powerhouse",
        "gallery",
        "service_lift",
        "section",
        "hoist",
    ] = "mountains"
    hdri: ID | None = None
    weather: Literal["clear", "clouds", "fog"] = "clear"
    time_of_day: Literal["day", "sunrise", "sunset", "night"] = "sunset"


Style = Literal["Investigative", "Aviation", "Geographical", "Engineering"]
Visual = Literal[
    "reconstruction",
    "human",
    "establishing",
    "technical",
    "geography",
    "vehicle",
    "timeline",
    "data",
    "document",
    "archive",
    "parallax",
]


class Graphic(Model):
    kind: Literal[
        "title",
        "label",
        "measure",
        "arrow",
        "timeline",
        "compare",
        "highlight",
        "region",
        "route",
        "document",
        "counter",
    ]
    start: float = Field(default=0, ge=0)
    end: float = Field(gt=0)
    text: Name
    detail: str = Field("", max_length=140)
    target: ID | None = None
    to: ID | None = None
    position: tuple[float, float] = (0.06, 0.68)
    points: list[tuple[float, float]] = Field(default_factory=list, max_length=512)
    values: list[float] = Field(default_factory=list, max_length=32)

    @model_validator(mode="after")
    def check(self):
        if self.end <= self.start or any(
            not 0 <= x <= 1 for pair in [self.position, *self.points] for x in pair
        ):
            raise ValueError("Invalid graphic range or screen coordinates")
        if self.kind in ("region", "route", "document") and len(self.points) < (
            3 if self.kind == "region" else 2
        ):
            raise ValueError("Provide normalized screen points")
        if self.kind in ("measure", "arrow") and not (self.target and self.to):
            raise ValueError("Provide two projection targets")
        if self.kind in ("counter", "compare") and len(self.values) != 2:
            raise ValueError("Provide a pair of numbers")
        return self


class Direction(Model):
    visual: Visual
    subject: Name
    action: Name
    style: Style | None = None
    required: list[ID] = []
    links: list[ID] = []
    graphics: list[Graphic] = []
    review: Literal["Draft", "Needs improvement", "Approved", "Final rendered"] = (
        "Draft"
    )
    note: str = ""
    fictional: bool = False
    depth_mask: ID | None = None


class Projection(Model):
    """Two photographs frozen in the first camera's frustum, distances in metres."""

    foreground: ID
    background: ID
    near: float = Field(gt=0.03, lt=20000)
    far: float = Field(gt=0.03, lt=20000)

    @model_validator(mode="after")
    def check(self):
        if self.near >= self.far:
            raise ValueError("Foreground must be nearer than background")
        return self

    @property
    def images(self):
        return (self.foreground, self.background)


class Surface(Model):
    coat: float = Field(0, ge=0, le=1, exclude_if=lambda v: v == 0)
    anisotropy: float = Field(0, ge=0, le=1, exclude_if=lambda v: v == 0)
    subsurface: float = Field(0, ge=0, le=1, exclude_if=lambda v: v == 0)
    opacity: float = Field(1, ge=0, le=1, exclude_if=lambda v: v == 1)
    ior: float = Field(1.5, ge=1, le=3, exclude_if=lambda v: v == 1.5)
    emission: float = Field(0, ge=0, le=1000, exclude_if=lambda v: v == 0)
    displacement_m: float = Field(0, ge=0, le=0.1, exclude_if=lambda v: v == 0)
    albedo: Color | None = None
    roughness: float | None = Field(None, ge=0, le=1)
    metallic: float | None = Field(None, ge=0, le=1)
    transmission: float = Field(0, ge=0, le=1)
    maps: dict[
        Literal["albedo", "normal", "roughness", "metallic", "ao", "height", "opacity", "emission", "coat", "transmission"], ID
    ] = {}
    tiling: float = Field(1, gt=0, le=1000)

    @model_validator(mode="after")
    def validate_maps(self):
        if self.displacement_m and "height" not in self.maps:
            raise ValueError("Displacement requires a height map")
        if "emission" in self.maps and not self.emission:
            raise ValueError("Emission map requires positive emission strength")
        return self


class Film(Model):
    theme: Literal[
        "neutral",
        "investigative",
        "historical",
        "aviation",
        "geopolitical",
        "engineering",
    ] = "neutral"
    rig: Literal[
        "investigation",
        "daylight",
        "corporate",
        "factory",
        "underground",
        "sunset",
        "overcast",
        "city",
        "airfield",
        "natural",
        "product",
    ]
    exposure: float = Field(0, ge=-5, le=5)
    kelvin: int = Field(6000, ge=2000, le=11000)
    contrast: float = Field(1, ge=0.5, le=1.6)
    saturation: float = Field(1, ge=0, le=2)
    shadows: float = Field(0, ge=0, le=0.16)
    haze: float = Field(0, ge=0, le=0.1)
    volume: float = Field(0, ge=0, le=0.1)
    clouds: float = Field(0, ge=0, le=1)
    weather: Literal["clear", "rain", "snow", "dust", "smoke"] = "clear"
    wind: float = Field(1, ge=-20, le=20)
    vignette: float = Field(0, ge=0, le=0.5)
    grain: float = Field(0, ge=0, le=5)
    glow: float = Field(0, ge=0, le=0.4)
    denoise: bool = True
    surfaces: dict[ID, Surface] = {}


class CutDecision(Model):
    reference_time: float = Field(0, ge=0, exclude_if=lambda v: v == 0)
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    status: Literal["Draft", "Needs improvement", "Approved", "Final rendered"]
    reference: ID | None = None


class Scene(Model):
    decisions: dict[ID, CutDecision] = Field(
        default_factory=dict, max_length=2000, exclude_if=lambda v: not v
    )
    world: WorldPlan | None = Field(None, exclude_if=lambda v: v is None)
    simulation: Simulation | None = Field(None, exclude_if=lambda v: v is None)
    film: Film | None = Field(None, exclude_if=lambda x: x is None)
    projection: Projection | None = Field(None, exclude_if=lambda x: x is None)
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
    direction: Direction | None = Field(None, exclude_if=lambda x: x is None)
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
    gestures: list[Gesture] = Field(
        default_factory=list, exclude_if=lambda items: not items
    )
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
        if self.environment.preset in ("cave", "district", "exhibit"):
            if not self.world or self.classification != "Illustrative":
                raise ValueError(
                    "World generators require an illustrative modelling snapshot."
                )
            records = {o.id: o for o in self.world.objects}
            if set(records) != {o.id for o in self.objects} or not records:
                raise ValueError("World and scene must contain the same subjects.")
            for obj in self.objects:
                spec = records[obj.id]
                if obj.asset_id != spec.asset_id:
                    raise ValueError("Replan after changing a world asset.")
                if self.environment.preset == "cave":
                    if obj.performance:
                        if (
                            obj.performance not in ("swim", "stride", "lift")
                            or spec.kind != "human" or spec.editable
                            or spec.method not in ("local", "licensed")
                            or not spec.checksum
                        ):
                            raise ValueError("Pin a fitted human model for passage motion.")
                    elif obj.asset_id not in {"cf_survey", "cf_diver"}:
                        raise ValueError("Unsupported passage subject.")
                elif not spec.dimensions or not spec.editable:
                    raise ValueError(
                        "Metric staging requires a known structural envelope."
                    )
                else:
                    from math import degrees, isclose

                    from engine.renderer.stage.recipes import (
                        FINISHES,
                        RECIPES,
                        STRUCTURES,
                    )

                    if (
                        obj.scale != 1
                        or obj.position != spec.position
                        or any(obj.rotation[:2])
                        or not isclose(degrees(obj.rotation[2]), spec.yaw, abs_tol=1e-6)
                        or obj.color != spec.color
                        or max(spec.dimensions) > 150
                    ):
                        raise ValueError(
                            "Replan metric dimensions, transform or surface before rendering."
                        )
                    if obj.asset_id in STRUCTURES:
                        recipe = RECIPES[obj.asset_id]
                        if spec.generator_version != recipe.version:
                            raise ValueError(
                                "Generator version changed. Review the asset before replanning."
                            )
                        values = recipe.validate(obj.parameters)
                        if (
                            tuple(
                                values[k + "_cm"] / 100
                                for k in ("width", "depth", "height")
                            )
                            != spec.dimensions
                            or FINISHES[values["finish"]] != spec.material
                            or values["seed"] != self.world.seed
                        ):
                            raise ValueError("World envelope and recipe disagree.")
                    elif (
                        not spec.checksum
                        or spec.generator_version
                        or spec.method not in ("local", "licensed")
                    ):
                        raise ValueError(
                            "A replacement must pin the reviewed library model."
                        )
        for obj in self.objects:
            if obj.interaction == "roller" and not any(
                a.target == obj.id and a.kind == "walk" and a.distance > 0
                for a in self.actions
            ):
                raise ValueError("Wheeled baggage needs a walking action.")
            if obj.interaction == "guide" and (
                obj.position != (0, 0, 0)
                or any(obj.rotation)
                or obj.scale != 1
                or not any(
                    b.asset_id == "cf_belt"
                    and b.position == (0.52, 0, 0.63)
                    and not any(b.rotation)
                    and b.scale == 1
                    for b in self.objects
                )
                or not any(
                    a.target == obj.id and a.kind == "reach" for a in self.actions
                )
            ):
                raise ValueError(
                    "Replan the handler and belt together for calibrated contact."
                )
            required_set = {"cf_belt": "sorting", "cf_route_line": "chartroom"}.get(
                obj.asset_id
            )
            if required_set and (
                not self.cinematic or self.environment.preset != required_set
            ):
                raise ValueError("Specialist geometry needs its matching stage")
            if obj.asset_id == "cf_route_line" and (
                len(self.route) != 2
                or len(self.labels) != 2
                or self.route[0] == self.route[1]
                or any(abs(x) > 180 or abs(y) > 85 for x, y in self.route)
            ):
                raise ValueError("Provide two valid named route points")
            if obj.interaction and (
                not self.film
                or obj.clip_id
                or self.environment.preset
                != {"roller": "concourse", "guide": "sorting", "seated": "cabin"}[
                    obj.interaction
                ]
            ):
                raise ValueError(
                    "The selected interaction needs its calibrated stage and Atlas controls"
                )
        if self.simulation:
            modules = self.simulation.modules
            if ("gravity" in modules) != any(
                body.mass_kg is not None for body in self.objects
            ):
                raise ValueError("Gravity requires a rigid body on the studio deck")
            if self.simulation.accuracy == "B" and modules != ["gravity"]:
                raise ValueError(
                    "Only the isolated gravity demonstration supports classification B"
                )
        if self.simulation and bool(self.simulation.ocean) != (
            self.environment.preset == "ocean"
        ):
            raise ValueError("Ocean simulation requires the ocean set")
        for body in self.objects:
            if body.contact_material and body.mass_kg is None:
                raise ValueError("Contact material requires a rigid body")
            if body.wave_response is not None and (
                body.asset_id != "ship"
                or not self.simulation
                or not self.simulation.ocean
                or any(
                    t.target == body.id and t.channel == "rotation" for t in self.tracks
                )
                or body.position[2] != 0
                or any(
                    k.value[2] != 0
                    for t in self.tracks
                    if t.target == body.id and t.channel == "location"
                    for k in t.keys
                )
            ):
                raise ValueError(
                    "Wave response owns heave, pitch and roll. Use a survey ship with a level waterline path and no rotation track."
                )
            if body.mass_kg is not None and (
                not self.cinematic
                or self.environment.preset != "studio"
                or body.asset_id != "cf_bearing"
                or body.animation != "static"
                or body.grip
                or body.position[2] < 0.24 * body.scale
                or any(t.target == body.id for t in self.tracks)
            ):
                raise ValueError(
                    "Rigid bearings require a free studio body above the deck"
                )
        if self.film and not self.cinematic:
            raise ValueError("Film requires a Blender stage")
        materials = {o.id for o in self.objects}
        if self.environment.preset == "cave":
            materials.update(("rock", "mud"))
            if self.film:
                for role in ("rock", "mud"):
                    surface = self.film.surfaces.get(role)
                    if surface and (
                        set(surface.maps) - {"albedo", "height", "roughness"}
                        or surface != Surface(maps=surface.maps)
                    ):
                        raise ValueError("Cave rock and mud accept only albedo, height and roughness maps.")
        if self.film and set(self.film.surfaces) - materials:
            raise ValueError("Material override requires an object ID")
        if self.projection and (
            not self.cinematic
            or not self.direction
            or self.direction.visual != "parallax"
        ):
            raise ValueError("Camera projection requires a directed 2.5D Blender shot")
        if self.direction:
            visual = self.direction.visual
            if self.direction.fictional and self.classification == "Verified event":
                raise ValueError("A fictional shot cannot be marked verified")
            if visual == "document" and not any(
                g.kind == "document" for g in self.direction.graphics
            ):
                raise ValueError("Specify a document highlight")
            if self.direction.depth_mask and visual != "parallax":
                raise ValueError("Depth masks require parallax mode")
            if not self.projection and visual in (
                "document",
                "parallax",
                "archive",
                "timeline",
                "data",
            ):
                expected = {
                    "document": "photo",
                    "parallax": "photo",
                    "archive": "video",
                    "timeline": "title",
                    "data": "title",
                }[visual]
                if self.template != expected:
                    raise ValueError(f"{visual} requires {expected} media")
            elif not self.cinematic and not (
                self.template == "route" and visual == "geography"
            ):
                raise ValueError("A reconstructed shot must use a supported 3D subject")
            if not self.purpose or any(
                g.end > self.duration_seconds for g in self.direction.graphics
            ):
                raise ValueError("Specify purpose and keep graphics inside shot")
            if self.direction.visual == "parallax" and (
                (self.template != "photo" and not self.projection)
                or not self.direction.depth_mask
            ):
                raise ValueError("2.5D requires a photograph and depth mask")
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
        if self.direction:
            pins = {
                "cf_motor": {"rotor", "stator", "bearing"},
                "landform": {"plant", "launch"},
                "station": {"tower"},
                "lift": {"car", "landing", "depth"},
                "solo_lift": {"car", "landing", "depth"},
                "winding": {"primary", "backup", "release", "coil", "collar"},
            }
            targets = set(ids)
            for o in self.objects:
                targets.update(pins.get(o.asset_id, ()))
            if self.environment.preset == "gallery":
                targets.add("panel")
            if self.environment.preset == "service_lift":
                targets.update(("call_button", "status"))
            for g in self.direction.graphics:
                if any(k and k not in targets for k in (g.target, g.to)):
                    raise ValueError("Unknown tracking target")
                if g.kind == "highlight" and not g.target:
                    raise ValueError("A highlight requires a target")
        if "set" in ids:
            raise ValueError("set is reserved for the environment")
        for o in self.objects:
            if o.follow_path and (
                not self.cinematic
                or o.grip
                or not any(
                    t.target == o.id and t.channel == "location" for t in self.tracks
                )
            ):
                raise ValueError(
                    "Path alignment requires a free object with location keys"
                )
        if any(o.grip for o in self.objects) and not self.cinematic:
            raise ValueError("Attachments require a 3D scene")
        for obj in self.objects:
            if not obj.performance:
                continue
            swimming = obj.performance == "swim"
            if (not self.cinematic or obj.scale != 1 or obj.clip_id or obj.grip
                or obj.follow_path or obj.animation != "static"
                or any(t.target == obj.id for t in self.tracks)
                or (not swimming and (self.environment.preset not in ("studio","cave") or any(obj.rotation[:2])))
                or (swimming and (
                    self.environment.preset != "cave" or not self.world
                    or any(obj.position) or any(obj.rotation)
                ))
                or any(action.target == obj.id for action in self.actions)
                or (self.film and obj.id in self.film.surfaces)):
                raise ValueError("Fitted performance owns its metric motion, appearance and pose. Swimming needs a flooded route.")
        if any(o.clip_id for o in self.objects) and not self.cinematic:
            raise ValueError("skeletal clips require cinematic mode")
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
        water = self.environment.water_entry
        if water and (
            self.environment.preset != "estuary"
            or water.target not in ids
            or water.time >= self.duration_seconds
            or not self.cinematic
            or not any(
                t.target == water.target and t.channel == "location"
                for t in self.tracks
            )
        ):
            raise ValueError(
                "Water entry needs a tracked subject in an estuary and an in-range contact time"
            )
        channels = set()
        for tr in self.tracks:
            if tr.target not in ids | {"set"}:
                raise ValueError("Unknown animation target")
            if (
                tr.channel in ("travel", "alarm")
                and self.environment.preset != "service_lift"
            ):
                raise ValueError("Lift motion needs the service lift environment")
            if (tr.target == "set") != (
                tr.channel in ("light", "door", "wind", "travel", "alarm")
            ):
                raise ValueError("Channel cannot drive this target")
            key = (tr.target, tr.channel)
            if key in channels:
                raise ValueError("Duplicate motion track")
            channels.add(key)
            times = [k.time for k in tr.keys]
            if times != sorted(set(times)) or times[-1] > self.duration_seconds:
                raise ValueError("Invalid key times")
        if self.gestures and (not self.cinematic or not self.film):
            raise ValueError("Gesture overlays require cinematic film mode")
        for i, g in enumerate(self.gestures):
            if (
                g.target not in ids
                or g.end > self.duration_seconds
                or g.end - g.start < 2 * g.blend
            ):
                raise ValueError("Invalid gesture window")

            def mask(kind):
                return "arm" if kind in ("point", "wave") else "head"

            if any(
                h.target == g.target
                and mask(h.kind) == mask(g.kind)
                and h.start < g.end
                and g.start < h.end
                for h in self.gestures[:i]
            ):
                raise ValueError("Overlapping gesture masks")
            if any(o.id == g.target and o.clip_id for o in self.objects):
                raise ValueError("Bake imported upper-body gestures into their action")
            if mask(g.kind) == "arm" and any(
                a.target == g.target
                and (
                    (a.kind == "pickup" and g.end > a.start)
                    or (
                        a.kind in ("reach", "hold", "point", "wave", "type")
                        and a.start < g.end
                        and g.start < a.end
                    )
                )
                for a in self.actions
            ):
                raise ValueError("Hands already occupied")
        docs = set()
        ends = {}
        for a in self.actions:
            if a.kind in ("upstairs", "downstairs") and (
                not self.film
                or self.environment.preset != "studio"
                or len(self.actions) != 1
                or len(self.objects) != 1
                or a.start
                or a.end != self.duration_seconds
                or a.end < 2.5
                or any(self.objects[0].rotation)
                or self.tracks
                or self.objects[0].scale != 1
                or any(self.objects[0].position)
            ):
                raise ValueError(
                    "Use a single straight stair flight on the studio floor"
                )
            if a.kind == "run" and (
                a.end <= a.start or not 1 <= a.distance / (a.end - a.start) <= 4
            ):
                raise ValueError("Jog needs a distance and running speed")
            if a.target in docs and a.kind in (
                "reach",
                "hold",
                "point",
                "wave",
                "type",
            ):
                raise ValueError("File occupies both hands")
            if a.kind == "pickup":
                if (
                    docs
                    or not self.film
                    or self.environment.preset != "office"
                    or a.end - a.start < 1.65
                ):
                    raise ValueError(
                        "One document pickup requires the film office and time to reach"
                    )
                docs.add(a.target)
            if a.kind in ("read", "carry") and a.target not in docs:
                raise ValueError("Pick up the record before reading or carrying")
            if a.contact is not None:
                if not self.film or (
                    isinstance(a.contact, str)
                    and self.environment.preset
                    not in ("office", "corridor", "residential")
                ):
                    raise ValueError("Interaction target is missing from the film set")
                if a.kind != ("sit" if a.contact == "chair" else "reach"):
                    raise ValueError("Incompatible interaction action")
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
    delivery: Literal["preview", "study", "production"] | None = Field(
        None, exclude_if=lambda x: x is None
    )
    fidelity: Literal["illustrative", "photorealistic"] = Field(
        "illustrative", exclude_if=lambda v: v == "illustrative"
    )
    viewport: bool = Field(False, exclude_if=lambda x: not x)
    profile: Literal["Preview", "720p", "1080p", "1440p", "4K"] = "1080p"
    fps: Literal[12, 24, 30] = 24
    vertical: bool = False
    samples: int = Field(4, ge=1, le=1024)
    backend: Literal["CPU", "GPU", "EEVEE"] = "CPU"
    subtitles: bool = False
    motion_blur: bool = False
    lod: Literal["auto", "proxy", "full"] = "auto"

    @property
    def production(self):
        return self.delivery == "production" or self.fidelity == "photorealistic"

    @model_validator(mode="after")
    def production_intent(self):
        # Older clients express production through fidelity alone. When intent
        # conflicts, require the stronger checks instead of silently relabelling.
        if self.production:
            self.delivery = "production"
            self.fidelity = "photorealistic"
        return self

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
    style: Style | None = Field(None, exclude_if=lambda x: x is None)

    @model_validator(mode="after")
    def check(self):
        for keys in [
            [s.scene_id for s in self.scenes],
            [s.id for s in self.sources],
            [c.id for c in self.characters],
        ]:
            if len(keys) != len(set(keys)):
                raise ValueError("IDs must be unique")
        if any(
            s.environment.preset
            in ("concourse", "cabin", "sorting", "chartroom", "boulevard")
            for s in self.scenes
        ) and (self.settings.viewport or self.settings.backend == "EEVEE"):
            raise ValueError("Travel environments require Cycles.")
        if any(s.environment.preset == "cave" for s in self.scenes) and (
            self.settings.viewport or self.settings.backend == "EEVEE"
        ):
            raise ValueError(
                "The flooded cave requires Cycles for underwater lighting."
            )
        if self.settings.viewport and (
            self.settings.backend != "CPU"
            or any(
                s.template != "route"
                and (
                    not s.film or s.projection or s.film.surfaces or s.environment.hdri
                )
                for s in self.scenes
            )
        ):
            raise ValueError(
                "CPU viewport requires film sets without projections, HDRI or material overrides"
            )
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
                for o in scene.objects:
                    if o.interaction and not any(
                        c.id == o.asset_id and c.persona for c in self.characters
                    ):
                        raise ValueError("The interaction requires an Atlas actor")
                    if o.motion and not o.clip_id:
                        raise ValueError("Motion options need an animation asset")
                    advanced = any(g.target == o.id for g in scene.gestures) or any(
                        a.target == o.id
                        and a.kind
                        in (
                            "upstairs",
                            "downstairs",
                            "run",
                            "pickup",
                            "read",
                            "nod",
                            "listen",
                            "type",
                            "carry",
                            "look_down",
                        )
                        for a in scene.actions
                    )
                    if advanced and (
                        not scene.film
                        or not any(
                            c.id == o.asset_id and c.persona for c in self.characters
                        )
                    ):
                        raise ValueError("Use an Atlas character in a film scene")
                    if o.grip and (
                        o.grip.actor not in actors
                        or o.id in actors
                        or any(
                            t.target == o.id and t.channel in ("location", "rotation")
                            for t in scene.tracks
                        )
                    ):
                        raise ValueError(
                            "A hand attachment needs one actor and a free prop"
                        )
                if any(a.target not in actors for a in scene.actions):
                    raise ValueError("Action requires a character")
                if any(
                    o.clip_id
                    and (
                        (o.id not in actors and (o.motion is None or o.asset_id.startswith("cf_")))
                        or any(a.target == o.id for a in scene.actions)
                    )
                    for o in scene.objects
                ):
                    raise ValueError(
                        "Use one skeletal clip or procedural actions on a character"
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
    refresh: bool = False
