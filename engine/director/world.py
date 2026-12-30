"""Offline incremental director for registered metric worlds."""

import re
from datetime import datetime
from math import atan2, cos, degrees, hypot, radians, sin
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator

from engine.core.models import ID, Model
from engine.geospatial.site import profile, projection
from engine.geospatial.weather import astronomy

XYZ = tuple[float, float, float]
TARGETS = {
    "Gate C15": (0, 0, 5),
    "Terminal 3": (984, -390, 19),
    "Terminal 1": (142, -427, 19),
    "Terminal 2": (-510, 1385, 19),
    "Concourse C": (22, -44, 22),
    "Concourse B": (1003, -46, 22),
    "Concourse A": (2166, 23, 22),
    "Concourse D": (-1114, -66, 20),
}
Density = Annotated[int, Field(ge=0, le=100)]
Point = tuple[float, float, float, float]


class Camera(Model):
    position: XYZ = (439, 948, 416)
    target: XYZ = (0, 0, 5)
    yaw: float = Field(default=202, ge=-720, le=720)
    pitch: float = Field(default=35, ge=-90, le=90)
    roll: float = Field(default=0, ge=-180, le=180)
    shift: float = Field(default=0.180354, ge=-1, le=1)
    lens: float = Field(default=19.25, ge=8, le=800)
    sensor: float = Field(default=36, ge=5, le=100)
    aperture: float = Field(default=8, ge=0.5, le=64)
    focus: float = Field(default=800, ge=0.1, le=50000)
    dof: bool = False
    tracking: bool = False
    horizon: bool = True
    speed: float = Field(default=12, ge=0.01, le=200)
    motion: Literal[
        "approach",
        "static",
        "pan",
        "tilt",
        "forward",
        "backward",
        "left",
        "right",
        "rise",
        "descend",
        "orbit",
        "flyover",
        "path",
    ] = "approach"
    easing: Literal["smooth", "linear", "ease in", "ease out"] = "smooth"
    follow: str = Field(default="", max_length=60)
    keys: list[Point] = Field(default_factory=list, max_length=200)

    @model_validator(mode="after")
    def bounds(self):
        if (
            not 0.1 <= self.position[2] <= 50000
            or max(map(abs, self.position + self.target)) > 60000
        ):
            raise ValueError("Camera outside the supported local volume")
        if self.motion == "path" and len(self.keys) < 2:
            raise ValueError("Add at least two path points")
        if any(
            not 0 <= t <= 1 or not 0.1 <= z <= 50000 or max(abs(x), abs(y)) > 60000
            for t, x, y, z in self.keys
        ) or any(a[0] >= b[0] for a, b in zip(self.keys, self.keys[1:])):
            raise ValueError(
                "Camera keys need distinct ordered times and positive altitude"
            )
        return self


class Activity(Model):
    parked: int = Field(default=23, ge=0, le=23)
    taxi: int = Field(default=2, ge=0, le=2)
    traffic: Density = 85
    service: Density = 85
    crew: int = Field(default=3, ge=0, le=3)
    extra_a380: bool = False
    hidden: list[str] = Field(default_factory=list, max_length=25)
    replacements: dict[ID, str] = Field(default_factory=dict, max_length=23)


class Weather(Model):
    mode: Literal["manual", "historical", "live", "forecast", "cached"] = "manual"
    clouds: Density = 24
    base: float = Field(default=1400, ge=50, le=14000)
    visibility: float = Field(default=24000, ge=100, le=100000)
    wind: float = Field(default=3, ge=0, le=100)
    direction: float = Field(default=90, ge=0, le=360)
    rain: Density = 0
    dust: Density = 0
    lock: ID | None = None
    volumetric: bool = False
    exposure: float = Field(default=-0.22, ge=-8, le=8)


class Shot(Model):
    title: str = Field(default="Approach", max_length=80)
    duration: float = Field(default=10, gt=0, le=1800)
    camera: Camera = Field(default_factory=Camera)
    offset: float = Field(default=0, ge=0, le=1800)
    source_duration: float | None = Field(default=None, gt=0, le=1800)
    lock: bool = False
    enabled: bool = True


class Track(Model):
    locked: bool = False
    enabled: bool = True
    interpolation: Literal["LINEAR", "BEZIER", "CONSTANT"] = "LINEAR"
    keys: list[tuple[float, float]] = Field(default_factory=list, max_length=300)


class Plan(Model):
    world: ID
    digest: str = Field(pattern="^[a-f0-9]{64}$")
    local: datetime = datetime(2026, 9, 30, 7, 5)
    timezone: str = "Asia/Dubai"
    station: str = Field(default="OMDB", pattern="^[A-Z]{4}$")
    origin: tuple[float, float] = (55.3538921, 25.2531717)
    axis: float = -31.45
    fps: Literal[12, 24, 25, 30, 48, 50, 60] = 24
    height: Literal[216, 540, 720, 1080, 1440, 2160] = 1080
    aspect: Literal["16:9", "9:16"] = "16:9"
    quality: Literal["draft", "clean", "production", "cinematic", "custom"] = "draft"
    samples: int = Field(default=32, ge=1, le=1024)
    blur: bool = True
    threads: int = Field(default=2, ge=1, le=128)
    memory_mb: int = Field(default=5500, ge=512, le=131072)
    device: Literal["CPU", "GPU"] = "CPU"
    format: Literal["H264", "H265", "ProRes", "PNG", "EXR", "Blender"] = "H264"
    shots: list[Shot] = Field(
        default_factory=lambda: [Shot()], min_length=1, max_length=200
    )
    weather: Weather = Field(default_factory=Weather)
    activity: Activity = Field(default_factory=Activity)
    subject: str = "Airport"
    target: str = "Gate C15"
    airline: str = ""
    aircraft: str = ""
    notes: str = ""
    tracks: dict[
        Literal["Exposure", "Clouds", "Aircraft", "Vehicles", "Crew"], Track
    ] = Field(default_factory=dict)

    @property
    def count(self):
        return sum(round(q.duration * self.fps) for q in self.shots if q.enabled)

    @property
    def size(self):
        size = [self.height * 16 // 9, self.height]
        return size[::-1] if self.aspect == "9:16" else size

    @model_validator(mode="after")
    def valid(self):
        if self.local.tzinfo or not 1900 <= self.local.year <= 2100:
            raise ValueError("Use local wall time without UTC suffix")
        for kind, tr in self.tracks.items():
            low, high = (
                (-8, 8) if kind == "Exposure" else (0, 100 if kind == "Clouds" else 1)
            )
            if len({t for t, v in tr.keys}) != len(tr.keys) or any(
                not (0 <= t <= 1800 and low <= v <= high) for t, v in tr.keys
            ):
                raise ValueError("Invalid or duplicated track key")
        try:
            zone = ZoneInfo(self.timezone)
        except (KeyError, ValueError) as e:
            raise ValueError("Unknown timezone") from e
        t = self.local.replace(tzinfo=zone)
        if t.utcoffset() != t.replace(fold=1).utcoffset():
            raise ValueError("Ambiguous or nonexistent local time at a DST change")
        if not -180 <= self.origin[0] <= 180 or not -90 <= self.origin[1] <= 90:
            raise ValueError("Invalid longitude/latitude")
        if not 1 <= self.count <= 1800 * self.fps or any(
            round(q.duration * self.fps) < 1 for q in self.shots
        ):
            raise ValueError(
                "Choose at least one frame per shot and up to 30 minutes total"
            )
        if (
            self.quality == "production"
            and self.height < 1080
            or self.quality == "cinematic"
            and self.height != 2160
        ):
            raise ValueError(
                "Production requires 1080p or higher and cinematic requires 4K"
            )
        return self


def path_position(keys, t, easing):
    """Cubic Bézier spans with shared time derivatives and no axis overshoot."""
    i = next((j for j, k in enumerate(keys[1:]) if t <= k[0]), len(keys) - 2)
    a, b = keys[i : i + 2]
    dt = b[0] - a[0]
    u = min(1, max(0, (t - a[0]) / dt))

    def tangent(j, axis):
        if j in (0, len(keys) - 1):
            return 0.0
        left, center, right = keys[j - 1 : j + 2]
        l = (center[axis] - left[axis]) / (center[0] - left[0])
        r = (right[axis] - center[axis]) / (right[0] - center[0])
        return 2 * l * r / (l + r) if l * r > 0 else 0.0

    if easing != "smooth":
        r = {"linear": u, "ease in": u * u, "ease out": u * (2 - u)}[easing]
        return [x + (y - x) * r for x, y in zip(a[1:], b[1:])]
    result = []
    for axis in (1, 2, 3):
        start, end = a[axis], b[axis]
        left = start + tangent(i, axis) * dt / 3
        right = end - tangent(i + 1, axis) * dt / 3
        result.append(
            (1 - u) ** 3 * start
            + 3 * (1 - u) ** 2 * u * left
            + 3 * (1 - u) * u * u * right
            + u**3 * end
        )
    return result


def pose(c, t, duration):
    u = {
        "smooth": t * t * (3 - 2 * t),
        "linear": t,
        "ease in": t * t,
        "ease out": t * (2 - t),
    }[c.easing]
    x, y, z = c.position
    a, b, h = c.target
    yaw, pitch = c.yaw, c.pitch
    angle = radians(yaw)
    d = u * duration * c.speed
    m = c.motion
    if m == "approach":
        # Bounded asymptotic approach, no impact at long durations.
        f = duration * c.speed / (duration * c.speed + 390)
        x += (a - x) * (0.68 * t + 0.32 * u) * f
        y += (b - y) * (0.68 * t + 0.32 * u) * f
        z += (max(2, h) - z) * u * f * 0.88
    elif m in ("forward", "backward", "left", "right", "flyover"):
        angle += radians({"left": -90, "right": 90, "backward": 180}.get(m, 0))
        x += sin(angle) * d
        y += cos(angle) * d
    elif m == "pan":
        yaw += d / 5
    elif m == "tilt":
        pitch = min(90, pitch + d / 5)
    elif m in ("rise", "descend"):
        z += d * (1 if m == "rise" else -1)
    elif m == "orbit":
        v = d / max(1, hypot(x - a, y - b))
        x, y = (
            a + (x - a) * cos(v) - (y - b) * sin(v),
            b + (x - a) * sin(v) + (y - b) * cos(v),
        )
    elif m == "path":
        x, y, z = path_position(c.keys, t, c.easing)
    if c.tracking or (m == "orbit" and c.pitch != 90):
        yaw = degrees(atan2(a - x, b - y))
        pitch = degrees(atan2(z - h, hypot(a - x, b - y)))
    if z < 0.1 or max(abs(x), abs(y), z) > 60000:
        raise ValueError(
            "Trajectory exceeds world bounds. Reduce speed or change altitude."
        )
    return [x, y, z, yaw, pitch, 0 if c.horizon else c.roll]


def direct(plan, text, index=0):
    p = plan.model_copy(deep=True)
    if not 0 <= index < len(p.shots):
        raise ValueError("Unknown shot")
    s = p.shots[index]
    if s.lock:
        raise ValueError("Unlock this shot before directing it")
    c = s.camera
    q = re.sub(r"\bone[- ](minute|second)\b", r"1 \1", text.lower().replace("–", "-"))

    # Bound repeated digit/space scans on long transcripts.
    q = re.sub(r"\s+", " ", re.sub(r"\d{20,}", " ", q))

    def num(pattern):
        v = re.search(pattern, q)
        return float(v[1]) if v else None

    if v := re.search(
        r"(\d+(?:\.\d+)?)\s*[- ]?\s*(minutes?|mins?|seconds?|secs?|s)\b", q
    ):
        s.duration = float(v[1]) * (60 if v[2][0] == "m" else 1)
        s.source_duration = None
        s.offset = 0
    if "cockpit" in q or "passenger perspective" in q:
        raise ValueError(
            "This world has exterior aircraft only. Import a world with the required interior."
        )
    if v := num(r"(\d+)\s*fps"):
        p.fps = int(v)
    if v := num(r"(\d+)\s*mm"):
        c.lens = v
    if v := num(r"(\d+(?:\.\d+)?)\s*(?:m|metres?|meters?)\b(?!\s*(?:/|per\b))"):
        c.position = (
            *c.position[:2],
            c.position[2] + v
            if "higher" in q
            else c.position[2] - v
            if "lower" in q
            else v,
        )
    if (v := num(r"(\d+)\s*(?:%|percent)")) and "speed" in q:
        c.speed *= 1 + v / 100 * (-1 if "reduce" in q or "slower" in q else 1)
    if "aerial" in q:
        c.motion = "approach"
    if "high-altitude" in q or "high altitude" in q:
        c.position = (*c.position[:2], 1500)
    if "low-altitude" in q or "low altitude" in q:
        c.position = (*c.position[:2], 110)
    if "ground level" in q or "ground-level" in q:
        c.position = (*c.position[:2], 1.75)
        c.pitch = 0
        c.shift = 0
    if "follow" in q and ("taxi" in q or "flydubai" in q):
        c.follow = "K" if "indigo" in q else "Z"
        c.tracking = True
        c.shift = 0
    if v := num(r"(\d+(?:\.\d+)?)\s*(?:m/s|metres per second|meters per second)"):
        c.speed = v
    if (v := num(r"(?:yaw|heading)\s*(-?\d+(?:\.\d+)?)")) is not None:
        c.yaw = v
    for phrase, m in [
        ("pan", "pan"),
        ("tilt", "tilt"),
        ("orbit", "orbit"),
        ("flyover", "flyover"),
        ("static", "static"),
        ("push in", "forward"),
        ("dolly forward", "forward"),
        ("pull out", "backward"),
        ("truck left", "left"),
        ("truck right", "right"),
        ("crane up", "rise"),
        ("crane down", "descend"),
    ]:
        if re.search(r"\b" + phrase + r"\b", q):
            c.motion = m
    if (v := num(r"(\d+(?:\.\d+)?)\s*[- ]?degrees?")) is not None:
        c.pitch = v
    if re.search("top[ -]?down|satellite view", q):
        c.pitch, c.shift, c.tracking = 90, 0, False
        c.follow = ""
    targets = sorted((q.rfind(k.lower()), k) for k in TARGETS if k.lower() in q)
    if targets:
        p.target = targets[-1][1]
        c.target = TARGETS[p.target]
        if "closer" in q:
            c.position = tuple(0.7 * x + 0.3 * y for x, y in zip(c.position, c.target))
        if len(targets) > 1:
            c.motion = "path"
            c.keys = [(0, *c.position)] + [
                (
                    i / len(targets),
                    *TARGETS[k][:2],
                    max(60, c.position[2] * (1 - 0.55 * i / len(targets))),
                )
                for i, (_, k) in enumerate(targets, 1)
            ]
    for a in [
        "Emirates",
        "FlyDubai",
        "Air India",
        "IndiGo",
        "British Airways",
        "Qatar Airways",
        "United Airlines",
        "Air Canada",
    ]:
        if a.lower() in q:
            p.airline = a
    if v := re.search(r"\b(a380|737|777|787|a350|a320)\b", q):
        p.aircraft = v[1].upper()
        p.subject = "Aircraft"
    if "empty airport" in q:
        p.activity = Activity(parked=0, taxi=0, traffic=0, service=0, crew=0)
    if "quiet" in q:
        p.activity = Activity(parked=10, taxi=1, traffic=30, service=35, crew=1)
    if "normal operations" in q:
        p.activity = Activity()
    if "busy" in q:
        p.activity = Activity(traffic=95, service=95)
    if "peak" in q:
        p.activity = Activity(traffic=100, service=100)
    if "night operations" in q:
        p.activity = Activity(parked=17, taxi=1, traffic=45, service=60, crew=2)
    if "more" in q and "a380" in q:
        p.activity.extra_a380 = True
    for mode in ["draft", "clean", "production", "cinematic", "custom"]:
        if mode + " quality" in q or mode + " render" in q:
            p.quality = mode
            if mode == "cinematic":
                p.height = 2160
    if "4k" in q:
        p.height = 2160
    if v := num(r"(\d{3,4})p\b"):
        p.height = int(v)
    if "vertical" in q or "9:16" in q:
        p.aspect = "9:16"
    if "landscape" in q or "16:9" in q:
        p.aspect = "16:9"
    if "live weather" in q or "current weather" in q:
        p.local = datetime.now(ZoneInfo(p.timezone)).replace(tzinfo=None, microsecond=0)
    date = re.search(
        r"\b(?:\d{1,2} [a-z]+ \d{4}|[a-z]+ \d{1,2},? \d{4}|\d{4}-\d{2}-\d{2})\b", q
    )
    if date:
        for fmt in ("%Y-%m-%d", "%d %B %Y", "%B %d %Y", "%d %b %Y", "%b %d %Y"):
            try:
                d = datetime.strptime(date[0].replace(",", ""), fmt)
                break
            except ValueError:
                pass
        else:
            raise ValueError("Invalid date")
        p.local = datetime.combine(d, p.local.time())
    if re.search(r"\bmorning\b", q):
        p.local = p.local.replace(hour=7, minute=5, second=0)
    if "night" in q:
        p.local = p.local.replace(hour=22, minute=0, second=0)
    for event, field in (("sunrise", "sun_rise"), ("sunset", "sun_set")):
        if event in q:
            clock = astronomy(p).get(field)
            if clock is None:
                raise ValueError(
                    f"No {event} on this local date at the selected location"
                )
            p.local = datetime.combine(
                p.local.date(), datetime.strptime(clock, "%H:%M").time()
            )
    if tm := re.search(
        r"\b(\d{1,2}):(\d\d)\s*(am|pm)?", q.replace("16:9", "").replace("9:16", "")
    ):
        h = int(tm[1])
        if tm[3] and not 1 <= h <= 12:
            raise ValueError("Invalid 12-hour time")
        p.local = p.local.replace(
            hour=h % 12 + 12 * (tm[3] == "pm") if tm[3] else h,
            minute=int(tm[2]),
            second=0,
        )
    for mode in ["historical", "live", "forecast", "manual", "cached", "current"]:
        if mode in q and "weather" in q:
            p.weather.mode = "live" if mode == "current" else mode
            p.weather.lock = None
    for phrase, clouds, rain, visibility in [
        ("clear sky", 5, 0, 32000),
        ("overcast", 95, 0, 11000),
        ("rain", 90, 72, 4500),
        ("fog", 80, 0, 600),
        ("dust", 22, 0, 2000),
    ]:
        if re.search(r"\b" + phrase + r"(?:y|ing)?\b", q):
            p.weather.mode = "manual"
            p.weather.lock = None
            p.weather.clouds = clouds
            p.weather.rain = rain
            p.weather.visibility = visibility
            p.weather.dust = 70 if phrase == "dust" else 0
    if "real weather" in q or "actual weather" in q:
        delta = (
            p.local - datetime.now(ZoneInfo(p.timezone)).replace(tzinfo=None)
        ).total_seconds()
        p.weather.mode = (
            "live"
            if abs(delta) <= 3600
            else ("historical" if delta < 0 else "forecast")
        )
        p.weather.lock = None
    if "volumetric clouds" in q:
        p.weather.volumetric = True
    if "clear to overcast" in q:
        if p.tracks.get("Clouds", Track()).locked:
            raise ValueError("Unlock the Clouds track to change it")
        p.tracks["Clouds"] = Track(keys=[(0, 3), (p.count / p.fps, 98)])
    return Plan.model_validate(p.model_dump())


def geographic(plan, lon, lat):
    return projection(plan.origin, plan.axis)(lon, lat)


def aliases(text):
    return any(
        re.search(r"\b" + re.escape(a) + r"\b", text, re.IGNORECASE)
        for a in profile("omdb")["aliases"]
    )
