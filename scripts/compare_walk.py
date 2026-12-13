"""Measure the first office walk in two editable Blender deliveries at 12 Hz."""

import itertools
import json
import sys
from pathlib import Path

import bpy


def measure(project, scene):
    data = json.loads(project.read_bytes())
    walk = next(
        a
        for a in data["scenes"][0]["actions"]
        if a["target"] == "lead" and a["kind"] == "walk"
    )
    bpy.ops.wm.open_mainfile(
        filepath=str(scene.resolve()), load_ui=False, use_scripts=False
    )
    stage = bpy.context.scene
    assert stage.render.fps % 12 == 0
    root = stage.objects["lead"]
    (actor,) = [obj for obj in stage.objects if obj.type == "ARMATURE"]
    positions = []
    pelvis = []
    start = round(12 * walk["start"])
    stop = round(12 * walk["end"])
    # Include one stationary sample on either side where possible.
    for i in range(start - 1, stop + 2):
        stage.frame_set(max(0, i) * (stage.render.fps // 12))
        positions.append(root.matrix_world.translation.x)
        pelvis.append(actor.pose.bones["Pelvis"].head.y)
    speeds = [12 * (v - u) for u, v in itertools.pairwise(positions)]
    return {
        "interval_s": [start / 12, stop / 12],
        "forward_travel_m": positions[-2] - positions[1],
        "pelvis_lateral_range_local_m": max(pelvis) - min(pelvis),
        "start_quarter_second_m_s": sum(speeds[1:4]) / 3,
        "last_quarter_second_m_s": sum(speeds[-4:-1]) / 3,
        "peak_m_s": max(speeds),
        "max_speed_change_per_twelfth_s": max(
            abs(x - y) for x, y in itertools.pairwise(speeds)
        ),
        "forward_speed_m_s": [round(x, 5) for x in speeds],
    }


if __name__ == "__main__":
    baseline, current = map(Path, sys.argv[-2:])
    result = {
        "Phase2": measure(baseline / "A.json", baseline / "A.blend"),
        "Phase3": measure(current / "Projects/A.json", current / "Blender/A.blend"),
    }
    (current / "walk-comparison.json").write_text(json.dumps(result, indent=2) + "\n")
