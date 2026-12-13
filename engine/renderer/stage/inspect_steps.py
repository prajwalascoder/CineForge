"""Check evaluated soles against the actual top faces of the practice flight."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

folder = Path(sys.argv[-1])
report = {}
for name in ("run", "upstairs", "downstairs", "walk"):
    bpy.ops.wm.open_mainfile(
        filepath=str((folder / "Blender" / f"{name}.blend").resolve()),
        load_ui=False,
        use_scripts=False,
    )
    scene = bpy.context.scene
    shoes = [o for o in scene.objects if o.name.startswith("Oxford sole")]
    steps = []
    for o in scene.objects:
        if o.name.startswith("Riser"):
            bounds = [o.matrix_world @ Vector(p) for p in o.bound_box]
            steps.append(
                (
                    min(p.x for p in bounds),
                    max(p.x for p in bounds),
                    max(p.z for p in bounds),
                )
            )
    assert len(shoes) == 2 and len(steps) == (4 if name.endswith("stairs") else 0)
    heights = []
    poses = set()
    for f in range(scene.frame_end + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        markers = []
        gaps = []
        for o in shoes:
            ev = o.evaluated_get(dg)
            for v in ev.data.vertices:
                p = ev.matrix_world @ v.co
                gaps.append(
                    p.z - max((z for a, b, z in steps if a < p.x < b), default=0)
                )
            markers.append(tuple(round(x, 5) for x in p))
        heights.append(min(gaps))
        poses.add(tuple(markers))
    report[name] = {
        "frames": len(heights),
        "distinct_foot_poses": len(poses),
        "penetration_mm": 1000 * max(0, -min(heights)),
        "unsupported_frames": sum(d > 0.003 for d in heights),
    }
print(report)
(folder / "Checks" / "footing.json").write_text(json.dumps(report, indent=2) + "\n")
