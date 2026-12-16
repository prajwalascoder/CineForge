"""Camera cuts share a scene clock. All frame intervals are half-open."""

from hashlib import sha256
from math import dist

from engine.core.models import Render
from engine.scene_compiler.plan import compile_plan


def endpoints(scene, final):
    """Authored boundary values, as distinct from evaluated Blender poses."""
    states = {
        obj.id: {
            "asset": obj.asset_id,
            "scale": obj.scale,
            "color": obj.color,
            "location": obj.position,
            "rotation": obj.rotation,
            "interaction": obj.interaction,
        }
        for obj in scene.objects
    }
    for track in scene.tracks:
        states.setdefault(track.target, {})[track.channel] = track.keys[
            -1 if final else 0
        ].value
    return states


def compare(previous, scene, start, warnings):
    same = previous.environment.preset == scene.environment.preset
    if same:
        if (
            previous.environment != scene.environment
            or previous.lighting != scene.lighting
        ):
            warnings.append(
                "Check weather, light or time change from " + previous.scene_id
            )
        if (
            previous.simulation
            and scene.simulation
            and (
                abs(
                    previous.simulation.start
                    + previous.duration_seconds
                    - scene.simulation.start
                )
                > 0.001
            )
        ):
            warnings.append("Simulation clock break after " + previous.scene_id)
    end = endpoints(previous, True)
    for key in sorted(start.keys() & end.keys()):
        before, after = end[key], start[key]
        for field in ("asset", "color", "scale"):
            if before.get(field) != after.get(field):
                warnings.append(f"{key} changed {field} since {previous.scene_id}")
        if same:
            for field in ("location", "rotation", "spin", "gear", "door", "travel"):
                if (
                    field in before
                    and field in after
                    and dist(before[field], after[field]) > 0.002
                ):
                    warnings.append(
                        f"{key} discontinuous {field} since {previous.scene_id}"
                    )
        elif before.get("interaction") != after.get("interaction"):
            warnings.append(
                f"Check {key} at set change · {before.get('interaction') or 'free'} → {after.get('interaction') or 'free'}"
            )


def manifest(project, segments=None):
    if segments is None:
        segments = compile_plan(Render(project=project))[0]
    fps = project.settings.fps
    seen = {}
    result = {}
    for seg in segments:
        s = seg.scene
        warnings = []
        start = endpoints(s, False)
        for link in s.direction.links if s.direction else ():
            if link in seen:
                compare(seen[link], s, start, warnings)
        seen[s.scene_id] = s
        cuts = [(round(k.start * fps), i, k.camera) for i, k in enumerate(s.shots)]
        if not cuts or cuts[0][0] > 0:
            cuts.insert(0, (0, -1, s.camera))
        items = []
        for j, (first, index, cam) in enumerate(cuts):
            stop = cuts[j + 1][0] if j + 1 < len(cuts) else seg.length
            key = "base" if index < 0 else f"camera{index}"
            digest = sha256(
                f"{seg.key}/{first}/{stop}/{s.narration}/{s.sources}".encode()
            ).hexdigest()
            decision = s.decisions.get(key)
            stale = bool(decision and decision.digest != digest)
            if stale:
                warnings.append(f"Cut {j + 1} changed since review")
            items.append(
                {
                    "id": key,
                    "index": index,
                    "first": first,
                    "stop": stop,
                    "frame": seg.offset + first,
                    "digest": digest,
                    "reference": decision.reference if decision else None,
                    "reference_time": decision.reference_time if decision else 0,
                    "status": decision.status if decision and not stale else "Draft",
                    "clock": (s.simulation.start if s.simulation else seg.offset / fps)
                    + first / fps,
                    "camera": cam.model_dump(mode="json"),
                    "actions": [
                        a.target + " · " + a.kind
                        for a in s.actions
                        if a.start * fps < stop and a.end * fps > first
                    ],
                    "completed": [
                        a.target + " · " + a.kind
                        for a in s.actions
                        if a.end * fps <= first
                    ],
                }
            )
        result[s.scene_id] = {
            "cuts": items,
            "warnings": warnings,
            "entry": start,
            "exit": endpoints(s, True),
            "seed": s.seed,
            "environment": s.environment.model_dump(mode="json"),
            "lighting": s.lighting.model_dump(mode="json"),
        }
    return result
