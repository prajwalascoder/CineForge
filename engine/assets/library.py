import hashlib
import json
import os
from io import BytesIO
from pathlib import Path
from threading import RLock
from time import monotonic

import numpy as np
from PIL import Image, ImageOps

from engine.assets.intelligence import assess, classification, rights, search
from engine.assets.models import LIMIT, archive, inspect_model, validate_container
from engine.core.config import DATA, ROOT, run
from engine.core.models import Asset, uid

LIB = DATA / "library"
TYPES = {
    key: category
    for category, exts in {
        "photo": "jpg jpeg png webp",
        "audio": "mp3 wav webm ogg m4a",
        "video": "mp4",
        "model": "glb obj fbx blend gltf dae",
        "animation": "bvh",
        "map": "geojson",
        "texture": "exr hdr",
        "graphic": "svg",
    }.items()
    for key in exts.split()
}
BUILTIN = {p.stem: p for p in (ROOT / "assets/builtin").iterdir()}


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect(
    path,
    key,
    name,
    license,
    source,
    tags,
    commercial_use="unknown",
    axis="AUTO",
    *,
    study_runner=None,
):
    ext = path.suffix.lower()[1:]
    cat = TYPES[ext]
    a = Asset(
        id=key,
        origin="licensed" if source.startswith(("https://", "http://")) else "local",
        name=name,
        category=cat,
        license=license,
        source=source,
        tags=tags,
        location=path.name,
        checksum=sha(path),
        commercial_use=commercial_use,
        up_axis=axis,
    )
    thumb = LIB / (key + ".thumb.jpg")
    if cat == "photo":
        with Image.open(path) as im:
            a.dimensions = list(im.size)
            im.thumbnail((480, 270))
            ImageOps.exif_transpose(im).convert("RGB").save(thumb, quality=87)
    if cat in ("audio", "video"):
        a.duration = float(
            run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "csv=p=0",
                    str(path),
                ]
            )
        )
        if not 0 < a.duration <= 7200:
            raise ValueError("Media length must be between 0 and 7200 seconds")
        if cat == "video":
            run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(path),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=480:-2",
                    str(thumb),
                ]
            )
        else:
            pcm = np.frombuffer(
                run(
                    [
                        "ffmpeg",
                        "-loglevel",
                        "error",
                        "-i",
                        str(path),
                        "-ac",
                        "1",
                        "-ar",
                        "4000",
                        "-f",
                        "s16le",
                        "-",
                    ]
                ),
                "<i2",
            )
            bins = max(1, min(4096, int(a.duration * 64), len(pcm)))
            step = len(pcm) // bins
            amps = np.abs(pcm[: bins * step].reshape(bins, step).astype(float)).max(
                axis=1
            )
            a.peaks = np.round((amps / max(1, amps.max())) ** 0.65, 3).tolist()
    if (
        cat == "map"
        and json.loads(path.read_text(encoding="utf-8")).get("type")
        != "FeatureCollection"
    ):
        raise ValueError("Expected a GeoJSON FeatureCollection")
    if cat in ("model", "animation"):
        validate_container(path)
        if study_runner:
            info = inspect_model(path, thumb, axis, runner=study_runner, study=True)
        else:
            info = inspect_model(path, thumb, axis)
        if info["animations"] and info["bones"] and not info["polygons"]:
            info["category"] = "animation"
        a = Asset.model_validate({**a.model_dump(), **info})
        a.production_class = classification(a)
        if a.skin_audit.get("status") == "failed":
            a.production_class = "rejected"
        a.normalized_dimensions = [round(d * a.scale, 6) for d in a.dimensions]
        a.quality_score, a.suggested_quality = assess(a)
    if cat == "texture":
        info = json.loads(
            run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=width,height",
                    "-of",
                    "json",
                    str(path),
                ]
            )
        )["streams"][0]
        a.dimensions = [info["width"], info["height"]]
        run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-vf",
                "scale=480:-2",
                str(thumb),
            ]
        )
    if thumb.exists():
        a.thumbnail = thumb.name
    return a


def save(a):
    tmp = LIB / (uid() + ".tmp")
    tmp.write_text(a.model_dump_json(), encoding="utf-8")
    os.replace(tmp, LIB / (a.id + ".json"))


def install_generated(asset, path):
    """Publish metadata last so readers never observe a partial version."""
    if not asset.generation or asset.approved or sha(path) != asset.checksum:
        raise ValueError("Invalid generated model evidence.")
    with _ingest_lock:
        target = LIB / asset.location
        if (LIB / f"{asset.id}.json").exists() or (
            target.exists() and not target.samefile(path)
        ):
            raise ValueError("Generated ID conflict. The existing asset was preserved.")
        # Recover after a stop between linking the file and saving metadata.
        if not target.exists():
            os.link(path, target)
        try:
            save(asset)
        except Exception:
            target.unlink(missing_ok=True)
            raise


def seed():
    for k, path in BUILTIN.items():
        if (LIB / (k + ".json")).exists():
            continue
        source = (
            "CineForge • generated illustration"
            if path.suffix == ".jpg"
            else "CineForge • eSpeak NG scratch narration"
            if k.endswith("-vo")
            else "CineForge • synthesized score"
        )
        if k == "land":
            save(
                inspect(
                    path,
                    k,
                    "Natural Earth land 1:110m",
                    "Public domain",
                    "https://github.com/nvkelso/natural-earth-vector/releases/tag/v5.1.2",
                    ["geography"],
                )
            )
            continue
        save(
            inspect(
                path,
                k,
                k.replace("-vo", " narration").title(),
                "Project sample • review before publishing",
                source,
                ["aviation", "sample"],
            )
        )


def records():
    for p in sorted(LIB.glob("*.json")):
        asset = Asset.model_validate_json(p.read_bytes())
        asset.production_class = classification(asset)
        yield asset


def listing(offset=0, limit=None, query="", category=None):
    from itertools import islice

    matches = (a for a in records() if not category or a.category == category)
    if query.strip():
        matches = search(matches, query)
    return list(islice(matches, offset, None if limit is None else offset + limit))


def manifest():
    return [a.model_dump(exclude={"peaks"}) for a in records()]


def fetch(key):
    f = LIB / (key + ".json")
    if not f.exists():
        raise ValueError(f"Missing asset {key}")
    a = Asset.model_validate_json(f.read_text(encoding="utf-8"))
    if a.id != key:
        raise ValueError(f"Asset identity mismatch for {key}")
    return a, BUILTIN.get(key, LIB / a.location)


_ingest_lock = RLock()


def ingest(
    stream, filename, license, source, tags, commercial_use="unknown", axis="AUTO"
):
    with _ingest_lock:
        return _register(stream, filename, license, source, tags, commercial_use, axis)


def _register(stream, filename, license, source, tags, commercial_use, axis):
    started = monotonic()
    if Path(filename).suffix.lower() == ".zip":
        filename, packed = archive(stream)
        stream = BytesIO(packed)
    ext = Path(filename).suffix.lower()
    if ext[1:] not in TYPES:
        raise ValueError("Unsupported file type")
    key = uid()
    path = LIB / (key + ext)
    try:
        with path.open("wb") as f:
            while chunk := stream.read(1 << 20):
                if f.tell() + len(chunk) > LIMIT and TYPES[ext[1:]] in (
                    "model",
                    "animation",
                    "texture",
                ):
                    raise ValueError("Model import exceeds 128 MiB")
                f.write(chunk)
        digest = sha(path)
        for other in records():
            if other.checksum == digest:
                existing = BUILTIN.get(other.id, LIB / other.location)
                if not existing.is_file() or sha(existing) != digest:
                    if other.id in BUILTIN or existing.suffix != ext:
                        raise ValueError("Repair original asset storage")
                    path.replace(existing)
                else:
                    path.unlink()
                if (other.category == "model" and other.uv_status == "unchecked") or (
                    other.bones and (not other.skin_audit or other.skin_audit.get("unbound_meshes"))
                ):
                    # Refresh missing evidence without creating a second asset or
                    # letting a duplicate upload change its rights or identity.
                    validate_container(existing)
                    thumb = LIB / (key + ".thumb.jpg")
                    try:
                        evidence = inspect_model(existing, thumb, other.up_axis)
                    finally:
                        thumb.unlink(missing_ok=True)
                    other = Asset.model_validate({
                        **other.model_dump(),
                        "uv_status": evidence["uv_status"],
                        "geometry_issues": evidence["geometry_issues"],
                        "approved": False,
                        "reviewed_checksum": "",
                        "production_class": "rejected" if other.production_class == "rejected" else "preview",
                        "skin_audit": evidence.get("skin_audit", {}),
                        "shape_keys": evidence.get("shape_keys", []),
                        **{
                            key: evidence[key]
                            for key in ("bones", "hierarchy", "skeleton", "rig_issues", "clip_seconds", "animations")
                            if key in evidence
                        },
                    })
                    save(other)
                return other
        a = inspect(
            path, key, Path(filename).stem, license, source, tags, commercial_use, axis
        )
        a.processing_seconds = round(monotonic() - started, 4)
        save(a)
        return a
    except Exception:
        path.unlink(missing_ok=True)
        (LIB / (key + ".thumb.jpg")).unlink(missing_ok=True)
        raise


def inputs(project):
    """Load and verify the referenced files for diagnostics. Use dependencies for rendering."""
    keys = {project.timeline.music} if project.timeline.music else set()
    from engine.assets.resolver import PROCEDURAL

    known = (
        PROCEDURAL
        | {c.id for c in project.characters}
        | {
            "aircraft",
            "turbine",
            "station",
            "landform",
            "lift",
            "solo_lift",
            "winding",
            "truck",
            "ship",
            "character",
            "vehicle",
            "cube",
            "sphere",
        }
    )
    for s in project.scenes:
        if s.film:
            keys.update(
                k for surface in s.film.surfaces.values() for k in surface.maps.values()
            )
        if s.projection:
            keys.update(s.projection.images)
        if s.direction and s.direction.depth_mask:
            keys.add(s.direction.depth_mask)
        keys.update(o.clip_id for o in s.objects if o.clip_id)
        keys.update(layer.clip_id for o in s.objects if o.motion for layer in o.motion.layers)
        if s.asset_id:
            keys.add(s.asset_id)
        if s.environment.hdri:
            keys.add(s.environment.hdri)
        if s.voice:
            keys.add(s.voice)
        keys.update(o.asset_id for o in s.objects if o.asset_id not in known)
    files = {}
    pending = list(keys)
    while pending:
        k = pending.pop()
        if k in files:
            continue
        a, path = fetch(k)
        if not path.exists() or sha(path) != a.checksum:
            raise ValueError(f"Missing or changed asset {a.name}")
        files[k] = (a, path)
        pending.extend(a.dependencies)
    return files


def dependencies(project):
    from engine.assets.fidelity import blockers, review_inputs
    from engine.assets.matching import actor_roles, check_transfer

    files = inputs(project)
    review_inputs(project, files)
    if project.timeline.music and files[project.timeline.music][0].category != "audio":
        raise ValueError("Invalid music track")
    for s in project.scenes:
        if s.film:
            for surface in s.film.surfaces.values():
                for k in surface.maps.values():
                    if (
                        files[k][0].category != "photo"
                        or files[k][1].suffix.lower() == ".svg"
                    ):
                        raise ValueError("PBR maps require raster images")
        if s.world:
            for item in s.world.objects:
                if item.checksum and (
                    item.asset_id not in files
                    or files[item.asset_id][0].checksum != item.checksum
                ):
                    raise ValueError(f"Recheck the pinned model for {item.id}")
                if item.editable and item.asset_id in files:
                    selected = files[item.asset_id][0]
                    if (
                        not selected.approved
                        or tuple(selected.dimensions) != item.dimensions
                        or item.checksum != selected.checksum
                    ):
                        raise ValueError(
                            f"Model review or measured scale required for {item.id}"
                        )
        if project.settings.delivery == "study" or project.settings.profile in ("1080p", "1440p", "4K"):
            for k in [s.asset_id, *(o.asset_id for o in s.objects)]:
                if k in ("cube", "sphere") or (
                    k in files and files[k][0].quality in ("placeholder", "proxy")
                ):
                    raise ValueError(
                        f"Replace placeholder {k} with a reviewed asset before production"
                    )
        if project.category == "Cinematic study":
            for o in s.objects:
                if o.asset_id not in files:
                    continue
                a = files[o.asset_id][0]
                if not rights(a) or a.missing:
                    raise ValueError(
                        f"Confirm model rights and dependencies for {a.name}"
                    )
                if (
                    project.settings.profile not in ("Preview", "720p")
                    and not a.approved
                    and any(
                        c.preset in ("Detail", "Close-up", "Extreme close-up")
                        and (c.target or s.objects[0].id) == o.id
                        for c in [s.camera, *[shot.camera for shot in s.shots]]
                    )
                ):
                    raise ValueError("Approve model before close-up export")
        if s.direction:
            d = s.direction
            layers = s.projection.images if s.projection else ()
            attached = {
                *layers,
                s.asset_id,
                d.depth_mask,
                s.environment.hdri,
                *[o.asset_id for o in s.objects],
                *[o.clip_id for o in s.objects],
                *(layer.clip_id for o in s.objects if o.motion for layer in o.motion.layers),
            }
            if set(d.required) - attached:
                raise ValueError(
                    f"{s.title}: requested assets are missing from the shot"
                )
            if d.visual in ("archive", "parallax", "document"):
                for k in (s.asset_id, d.depth_mask, *layers):
                    if not k:
                        continue
                    a = files[k][0]
                    if (
                        any(
                            x in (a.source + " " + a.license).lower()
                            for x in (
                                "google images",
                                "images.google.",
                                "google.com/search",
                            )
                        )
                        or a.commercial_use != "allowed"
                        or a.license.lower() in ("unknown", "unspecified")
                        or a.source.lower() == "unknown"
                    ):
                        raise ValueError(f"Verify individual media rights for {a.name}")
                if any(
                    files[k][0].category != "photo"
                    for k in (*layers, d.depth_mask)
                    if k
                ):
                    raise ValueError("Provide a raster depth mask")
                if (
                    d.visual == "archive"
                    and s.duration_seconds + s.media_offset
                    > files[s.asset_id][0].duration + 0.00001
                ):
                    raise ValueError(
                        "Archive clip is shorter than this shot. Looping is disabled."
                    )
        actors = {"character", *(c.id for c in project.characters)}
        for o in s.objects:
            target_roles = None
            if o.performance or (o.clip_id and o.asset_id not in actors):
                target_roles = actor_roles(files.get(o.asset_id, (None,))[0], o.performance)
            if o.motion and o.motion.layers:
                from engine.renderer.stage.motion_layers import schedule

                if not target_roles or not o.clip_id:
                    raise ValueError("Motion layers require an imported, skinned performer and a base clip.")
                fps = project.settings.fps
                count = int(s.duration_seconds * fps + 0.5)
                layers = o.motion.layers
                for window in schedule([layer.model_dump() for layer in layers], count, fps):
                    cue = o.motion if window.index == -1 else layers[window.index]
                    motion = files[o.clip_id if window.index == -1 else cue.clip_id][0]
                    if not rights(motion):
                        raise ValueError(f"Confirm motion rights for {motion.name} before using this layer.")
                    check_transfer(motion, cue, target_roles, window.count / fps, project.settings)
                    stop = cue.stop or motion.clip_seconds[cue.action or motion.animations[0]]
                    if not cue.loop and (stop - cue.start) / cue.speed + 0.0001 < (window.count - 1) / fps:
                        raise ValueError(f"Extend or loop {motion.name} to cover its transition.")
            elif o.clip_id:
                motion = files[o.clip_id][0]
                check_transfer(motion, o.motion, target_roles, s.duration_seconds, project.settings)
                if not rights(motion) and (
                    o.motion or project.settings.profile not in ("Preview", "720p")
                ):
                    raise ValueError("Confirm motion rights before using this clip")
        if s.environment.hdri and files[s.environment.hdri][0].category != "texture":
            raise ValueError("Expected HDR or EXR")
        if s.voice and files[s.voice][0].category != "audio":
            raise ValueError("Invalid voice track")
        if s.asset_id and files[s.asset_id][0].category != (
            "map" if s.template == "route" else s.template
        ):
            raise ValueError("Asset does not match scene")
        if any(
            o.asset_id in files and files[o.asset_id][0].category != "model"
            for o in s.objects
        ):
            raise ValueError("Invalid model")
    issue = next(blockers(project, {k: item[0] for k, item in files.items()}), None)
    if issue:
        raise ValueError(issue)
    return files
