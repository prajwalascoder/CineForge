import hashlib
import json
from dataclasses import dataclass

from engine.assets.library import dependencies
from engine.core.models import Render, Scene


@dataclass
class Segment:
    scene: Scene
    length: int
    start: int
    stop: int
    offset: int
    key: str
    plate: str = ""
    refresh: bool = False


def renderer_revision(scene: Scene, characters=()):
    """Invalidate affected image caches when the corresponding renderer changes."""
    if any(o.interaction == "roller" for o in scene.objects):
        return 91
    if scene.environment.preset in (
        "sorting",
        "concourse",
        "cabin",
        "chartroom",
        "boulevard",
    ):
        return 90
    if any(o.asset_id == "aircraft" and o.travel_m for o in scene.objects):
        return 89
    if any(o.performance == "lift" or o.staged_case is not None for o in scene.objects):
        return 88
    if scene.environment.preset == "cave":
        return 87
    if any(o.performance or o.clip_id for o in scene.objects):
        return 86
    if (
        scene.environment.preset == "district"
        and scene.world
        and any(o.subject == "bridge" for o in scene.world.objects)
    ):
        return 84
    if scene.world or scene.environment.preset in ("cave", "district", "exhibit"):
        return 83
    if scene.cinematic and (
        scene.environment.preset in ("road", "airport", "desert", "mountains", "valley", "settlement")
        or (scene.film and (scene.film.rig == "natural" or scene.film.surfaces))
        or scene.camera.compose or any(shot.camera.compose for shot in scene.shots)
    ):
        return 82
    if scene.environment.preset == "road" or any(
        o.asset_id == "vehicle" for o in scene.objects
    ):
        return 77
    if any(o.mass_kg for o in scene.objects):
        return 78
    if scene.environment.preset == "ocean":
        return 74
    if (scene.film and scene.film.weather in ("rain", "dust", "snow")) or any(
        o.asset_id in ("truck", "vehicle") for o in scene.objects
    ):
        return 73
    if (
        scene.environment.preset == "underwater"
        or any(o.asset_id in ("cf_motor", "ship") for o in scene.objects)
        or scene.simulation
        or any(o.asset_id == "aircraft" or o.contact_material for o in scene.objects)
    ):
        return 72
    if scene.environment.preset == "estuary":
        return 62
    if scene.environment.preset == "settlement":
        return 61
    if scene.environment.preset == "valley" or any(o.parameters for o in scene.objects):
        return 60
    if scene.environment.preset == "airport" and scene.environment.weather == "clouds":
        return 54
    if scene.environment.preset == "studio" and not characters:
        return 53
    if scene.environment.preset in {
        "space",
        "underwater",
        "laboratory",
        "control_room",
    } or any(o.asset_id.startswith("cf_") for o in scene.objects):
        return 50
    if any(a.kind == "pickup" for a in scene.actions):
        return 43
    if any(c.persona for c in characters) or any(o.clip_id for o in scene.objects):
        return 42 if scene.environment.preset == "studio" else 41
    # Northwell sets were introduced with unlettered plates. Older sets baked
    # their overlays into the render. Separate both variants on every set.
    if scene.environment.preset == "gallery" or any(
        c.wardrobe == "workwear" for c in characters
    ):
        return 33 if scene.direction else 34
    if scene.environment.preset in (
        "relief",
        "powerhouse",
        "section",
        "hoist",
    ):
        return 22 if scene.direction else 32
    if scene.direction:
        return 31
    if scene.cinematic:
        return 24 if scene.template == "model" else 22
    return (
        4
        if scene.template in ("character", "vehicle", "aircraft", "model", "route")
        else 3
    )


def compile_plan(request: Render):
    p = request.project
    # Missing media in another shot must not block a targeted repair.
    selected = p
    if request.scene_id:
        selected = p.model_copy(
            update={"scenes": [s for s in p.scenes if s.scene_id == request.scene_id]}
        )
    files = dependencies(selected)
    fps = p.settings.fps
    cursor = 0
    segments = []
    for s in p.scenes:
        n = max(1, int(s.duration_seconds * fps + 0.5))
        if not request.scene_id or request.scene_id == s.scene_id:
            offset = 0 if request.scene_id else cursor
            start = max(0, request.first - offset)
            end = n if request.last is None else min(n, request.last + 1 - offset)
            if end > start:
                ids = {s.asset_id, s.environment.hdri, *[o.asset_id for o in s.objects]}
                if s.film:
                    ids.update(
                        k
                        for surface in s.film.surfaces.values()
                        for k in surface.maps.values()
                    )
                if s.projection:
                    ids.update(s.projection.images)
                if s.direction:
                    ids.add(s.direction.depth_mask)
                ids.update(o.clip_id for o in s.objects if o.clip_id)
                ids.update(layer.clip_id for o in s.objects if o.motion for layer in o.motion.layers)
                hashes = {k: a.checksum for k, (a, _) in files.items() if k in ids}
                data = s.model_dump(
                    mode="json",
                    exclude={
                        "decisions",
                        "voice",
                        "trim",
                        "sources",
                        "purpose",
                        "historical_context",
                        "chapter",
                        "scene_id",
                    },
                )
                if s.template != "chart" and s.environment.preset != "chartroom":
                    for key in ("chart", "values", "labels"):
                        data.pop(key)
                if not p.settings.subtitles:
                    data.pop("narration")
                cast = [c for c in p.characters if c.id in ids]
                direction = data.pop("direction", None)
                key = hashlib.sha256(
                    json.dumps(
                        [
                            renderer_revision(s, cast),
                            data,
                            p.settings.model_dump(mode="json"),
                            hashes,
                            [c.model_dump(mode="json") for c in cast],
                        ],
                        sort_keys=True,
                    ).encode()
                ).hexdigest()
                plate = key
                if direction:
                    finishing = [
                        direction["graphics"],
                        direction["style"] or p.style,
                        direction["visual"],
                        direction["fictional"],
                        direction["depth_mask"],
                    ]
                    key = hashlib.sha256(
                        json.dumps(
                            ["northwell-1", plate, finishing], sort_keys=True
                        ).encode()
                    ).hexdigest()
                segments.append(
                    Segment(s, n, start, end, cursor, key, plate, request.refresh)
                )
        cursor += n
    if not segments or (
        request.last is not None
        and request.last
        >= sum(
            int(s.duration_seconds * fps + 0.5)
            for s in p.scenes
            if not request.scene_id or s.scene_id == request.scene_id
        )
    ):
        raise ValueError("Frame range outside selection")
    return segments, files


def subtitle_text(segments, fps):
    def time(n):
        ms = round(n * 1000 / fps)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

    i = cursor = 0
    lines = []
    for seg in segments:
        if seg.scene.narration:
            i += 1
            lines.append(
                f"{i}\n{time(cursor)} --> {time(cursor + seg.stop - seg.start)}\n{seg.scene.narration}\n"
            )
        cursor += seg.stop - seg.start
    return "\n".join(lines)
