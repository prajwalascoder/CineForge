"""Record evaluated world transforms alongside the independently recoverable scene."""

import json
import math
from contextlib import contextmanager


@contextmanager
def recording(cache, scene, s, roots, fps):
    spec = s.get("simulation")
    if not spec:
        yield lambda frame: None
        return
    prior = {}
    actors = {o["id"]: o for o in s["objects"]}
    tmp = cache / "motion.partial"
    with tmp.open("w", encoding="utf-8") as out:

        def write(data):
            print(json.dumps(data, allow_nan=False, separators=(",", ":")), file=out)

        write(
            {
                "version": 1,
                "fps": fps,
                "seed": s["seed"],
                "simulation": spec,
                "environment": s["environment"],
                "weather": (s.get("film") or {}).get("weather", "clear"),
                "units": "m s rad",
            }
        )

        def record(frame):
            t = frame / fps
            row = {}
            diagnostics = []
            for name, obj in roots.items():
                point, q, _ = obj.matrix_world.decompose()
                data = {"position": list(point), "quaternion_wxyz": list(q)}
                if name in prior:
                    old, orientation = prior[name]
                    dq = orientation.rotation_difference(q)
                    angle = math.remainder(dq.angle, math.tau)
                    data["velocity"] = list((point - old) * fps)
                    data["angular_velocity_local"] = list(dq.axis * (angle * fps))
                prior[name] = (point, q)
                if "hull_speed" in obj:
                    data["speed"] = obj["hull_speed"]
                if actors[name].get("mass_kg"):
                    gap = point.z - 0.24 * obj.scale.x
                    data["deck_clearance"] = gap
                    if gap < -0.005:
                        diagnostics.append(f"{name} below deck by {-gap:.4f} m")
                if (scene.camera.matrix_world.translation - point).length < 0.15:
                    diagnostics.append(f"Camera near {name} origin")
                row[name] = data
            actions = [
                (a["target"], a["kind"])
                for a in s["actions"]
                if a["start"] <= t < a["end"]
            ]
            write(
                {
                    "frame": frame,
                    "time": spec["start"] + t,
                    "camera": scene.camera.name,
                    "entities": row,
                    "actions": actions,
                    "diagnostics": diagnostics,
                }
            )

        yield record
    tmp.replace(cache / "motion.jsonl")
