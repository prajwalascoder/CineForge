"""Scene-local estimates, based on measured jobs for the same renderer when available."""

import json
from math import dist
from pathlib import Path
from statistics import median

import psutil

from engine.core.config import DATA


def available_memory():
    free = psutil.virtual_memory().available
    try:
        limit = int(Path("/sys/fs/cgroup/memory.max").read_text())
        used = int(Path("/sys/fs/cgroup/memory.current").read_text())
        cache = next(
            int(line.split()[1])
            for line in Path("/sys/fs/cgroup/memory.stat").read_text().splitlines()
            if line.startswith("inactive_file ")
        )
        free = min(free, max(0, limit - used + cache))
    except (ValueError, OSError, StopIteration):
        pass
    return free


def measurements(settings):
    backend = "CPU viewport" if settings.viewport else settings.backend
    rows = {}
    # Read only recent measurements, never media or project snapshots.
    paths = sorted(
        (DATA / "render_cache").glob("*/runs.jsonl"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for path in paths[:80]:
        try:
            with path.open("rb") as f:
                f.seek(max(0, path.stat().st_size - 65536))
                lines = f.readlines()
            for line in reversed(lines):
                r = json.loads(line)
                if (
                    r.get("backend") != backend
                    or r.get("exit") != 0
                    or not r.get("setup")
                    or r["frames"] < 6
                ):
                    continue
                w, h = r["size"]
                sample_ratio = (
                    1 if settings.viewport else settings.samples / r["samples"]
                )
                cost = (
                    max(0, r["seconds"] - r["setup"])
                    * sample_ratio
                    / (r["frames"] * w * h)
                )
                rows.setdefault(r["environment"], []).append((cost, r["setup"]))
                break
        except (OSError, KeyError, ValueError, TypeError, ZeroDivisionError):
            continue
    return rows


def assess(board, needs, settings, project):
    w, h = settings.size
    free = available_memory()
    history = measurements(settings)
    result = []
    for i, b in enumerate(board.beats):
        items = [needs[k] for k in b.subjects]
        frames = round(b.duration * settings.fps)
        tri = sum(n.triangles or (50000 if n.kind == "human" else 14000) for n in items)
        proxy = settings.lod == "proxy" or (settings.lod == "auto" and settings.profile == "Preview")
        tri += {
            "ocean": 45000
            if settings.lod == "proxy"
            or (settings.lod == "auto" and settings.profile == "Preview")
            else 150000,
            "airport": 110000 if proxy else 250000,
            "road": 145000 if proxy else 995000,
            "valley": 155000 if proxy else 860000,
            "settlement": 59000 if proxy else 250000,
            "underwater": 18000,
            "cave": 225000 if proxy else 750000,
            "district": 95000 if proxy else 350000,
            "exhibit": 5000,
            "space": 7200,
        }.get(b.environment, 5000)
        if b.environment == "cave" and board.world and board.world.vista:
            tri += 205000 if proxy else 550000
        textures = sum(n.texture_bytes for n in items)
        changes = []
        review = []
        if b.environment == "settlement":
            review.append(
                "Fictional masonry and stylized Atlas clothing. Check period details."
            )
        if b.environment == "space":
            review.append("Illustrative size, trajectory and time.")
        if any(n.detail == "hero" and n.source == "CineForge" for n in items):
            review.append("Check procedural detail at close range.")
        if project:
            scene = project.scenes[i]
            for shot in scene.shots:
                c = shot.camera
                if c.position:
                    if dist(c.position, c.offset) < 0.25 and c.follow:
                        review.append("Check lens clearance at " + shot.id)
                    continue
                # Use evaluated Blender visibility probes only on supported, unspecified paths.
                if (
                    not b.cameras
                    and not c.compose
                    and items[0].kind == "human"
                    and b.environment == "studio"
                ):
                    c.compose = True
                    changes.append(
                        shot.id + " · enabled automatic framing and occlusion checks"
                    )
            if not b.cameras and b.environment == "settlement" and len(scene.shots) > 1:
                # Follow the group midpoint through the last half of the shot. Leave
                # extra space during the camera's eased start and stop.
                ends = {
                    e.actor: e.destination[0]
                    for e in b.events
                    if e.action in ("walk", "run") and e.destination
                }
                starts = [o.position[0] for o in scene.objects if o.id in ends]
                if starts:
                    end = sum(ends.values()) / len(ends)
                    mid = (sum(starts) / len(starts) + end) * 0.5
                    c = scene.shots[-1].camera
                    width = max(10, abs(end - mid) * 1.1) * (
                        1.7 if settings.vertical else 1
                    )
                    c.position = (mid + 2, -width, 2.6)
                    c.end_position = (end + 2, -width, 3.4)
                    c.offset = (mid + 1.15, -2, -0.65)
                    c.end_offset = (end, -2, -0.54)
                    changes.append(
                        "Tracked walking group and allowed lead room at the cut"
                    )
            if (
                not b.cameras
                and b.environment == "space"
                and len(items) == 1
                and items[0].selected == "cf_planet"
            ):
                c = scene.shots[0].camera
                d = 1.65 if settings.vertical else 1
                c.position = (0.1, -5.6 * d, 3.1 * d)
                c.end_position = (2.1 * d, -4.15 * d, 1.8 * d)
                changes.append("Reduced empty sky for a single planet")
            if (
                not b.cameras
                and b.environment == "space"
                and any(n.selected == "cf_asteroid" for n in items)
            ):
                # Bound the orbit inside the shorter image dimension, including the near side.
                c = scene.shots[0].camera
                reach = max(
                    dist(o.position, (0, 0, 0)) + 0.36 * o.scale for o in scene.objects
                )
                required = reach * (
                    c.focal_length_mm * max(w, h) / (16 * min(w, h)) + 0.5
                )
                for attr in ("position", "end_position"):
                    point = getattr(c, attr)
                    if point and 0 < dist(point, (0, 0, 0)) < required:
                        setattr(
                            c,
                            attr,
                            tuple(v * required / dist(point, (0, 0, 0)) for v in point),
                        )
                        changes.append(
                            "Widened orbital view to keep the full path inside the frame"
                        )
            if not b.cameras and scene.environment.preset == "valley":
                car = next((o for o in scene.objects if o.asset_id == "cf_train"), None)
                if car:
                    # Allow enough horizontal space for the entire consist in wide shots.
                    for shot in scene.shots:
                        c = shot.camera
                        if (
                            c.position
                            and c.preset in ("Tracking shot", "Aerial")
                            and c.offset[0] == 0
                        ):
                            clearance = (
                                11.8
                                * car.parameters["cars"]
                                * car.scale
                                * c.focal_length_mm
                                / 30
                            )
                            for attr in ("position", "end_position"):
                                point = getattr(c, attr)
                                if point and abs(point[1]) < clearance:
                                    setattr(c, attr, (point[0], -clearance, point[2]))
                                    changes.append(
                                        f"{shot.id} · increased {attr} clearance to {clearance:.1f} m"
                                    )
            scene.camera = scene.shots[0].camera if scene.shots else scene.camera
        samples = history.get(b.environment, [])
        seconds = (
            round(median([setup + cost * frames * w * h for cost, setup in samples]), 1)
            if samples
            else None
        )
        memory = round(
            (320 << 20)
            + tri * 280
            + textures
            + w * h * (64 if settings.viewport else 120)
        )
        # Retain room for keyed animation curves and wave deformation buffers.
        if b.environment == "ocean":
            memory += (
                tri * 80
                + frames * sum(e.action == "sail" for e in b.events) * 126 * 9 * 100
            )
        if b.weather in ("rain", "snow", "dust"):
            memory += frames * 320 * 3 * 100
        memory_blocked = memory > free
        if memory_blocked:
            review.append("Estimated working set exceeds free RAM. Lower resolution.")
        if b.weather == "fog":
            review.append("Check atmosphere and visibility in the preview.")
        result.append(
            {
                "scene": b.id,
                "entities": len(items),
                "frames": frames,
                "triangles": tri,
                "texture_bytes": textures,
                "memory_blocked": memory_blocked,
                "estimated_mib": round(memory / 2**20),
                "seconds": seconds,
                "observations": len(samples),
                "actions": len(b.events),
                "physics": sum(n.physics != "kinematic" for n in items),
                "lighting": b.lighting,
                "weather": b.weather,
                "changes": changes,
                "review": review,
                "resolved": all(n.selected for n in items),
            }
        )
    return result
