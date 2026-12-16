"""Check a saved CineForge cave swim in Blender, without loading embedded scripts.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
    -P scripts/inspect_karst.py -- path/to/scene.blend
"""

import json
import sys
from pathlib import Path


def inspect(scene):
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import intersect_point_line

    objects = scene.objects
    tunnel = objects["Limestone passage"].data
    for name in ("Limestone passage", "Karst escarpment", "Floodline"):
        data = objects[name].data
        if (
            not data.uv_layers.active
            or not data.materials
            or any(face.area < 1e-10 for face in data.polygons)
        ):
            raise ValueError(f"Inspect the UVs, material and face areas of {name}")
    clearance = BVHTree.FromPolygons(
        [v.co for v in tunnel.vertices], [tuple(f.vertices) for f in tunnel.polygons]
    )

    def signed(point):
        close, normal, _, distance = clearance.find_nearest(point)
        return distance if normal.dot(point - close) >= 0 else -distance

    wire = objects["Fixed guideline"]
    a, b = (wire.matrix_world @ v.co.xyz for v in wire.data.splines[0].points)
    glove = objects["Glove"]
    probes = [
        o
        for o in objects
        if o.name.split(".")[0]
        in {
            "Pressure vessel",
            "Helmet",
            "Fin blade",
            "Drysuit",
            "Torch",
            "Boot",
        }
        and o.type == "MESH"
    ]
    if "Diver wake" not in objects["Floodline"].modifiers or len(probes) < 9:
        raise ValueError("Expected the equipped swimmer and animated floodline.")
    grip, body, camera = [], [], []
    poses = set()
    angles = set()
    cuts = set()
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        contact = glove.matrix_world.translation
        projection, u = intersect_point_line(contact, a, b)
        if not 0 <= u <= 1:
            raise ValueError(f"Hand outside the anchor span on frame {frame}")
        grip.append((contact - projection).length)
        eye = scene.camera.matrix_world.translation
        cuts.add(scene.camera.name)
        poses.add(tuple(round(x, 5) for x in eye))
        angles.add(round(objects["Heel"].rotation_euler.y, 4))
        if eye.x > 0:
            camera.append(signed(eye))
        # These objects are rigid segments. The test evaluates all original
        # mesh vertices in each segment's animated world transform.
        body.append(
            min(signed(o.matrix_world @ v.co) for o in probes for v in o.data.vertices)
        )
    return {
        "frames": len(grip),
        "cameras": len(cuts),
        "camera_positions": len(poses),
        "heel_angles": len(angles),
        "max_grip_pivot_to_guide_m": max(grip),
        "min_equipment_shell_clearance_m": min(body),
        "min_interior_eye_shell_clearance_m": min(camera),
        "probe_mesh_count": len(probes),
        "limitation": "Sampled frame positions against the rock shell only. No continuous, self-collision or fingertip test.",
    }


if __name__ == "__main__":
    import bpy

    scene_file = Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True)
    bpy.ops.wm.open_mainfile(filepath=str(scene_file), load_ui=False, use_scripts=False)
    result = inspect(bpy.context.scene)
    print(json.dumps(result, allow_nan=False))
    if (
        result["max_grip_pivot_to_guide_m"] > 0.001
        or min(
            result["min_equipment_shell_clearance_m"],
            result["min_interior_eye_shell_clearance_m"],
        )
        <= 0
        or result["cameras"] < 3
        or result["heel_angles"] < 3
    ):
        raise ValueError("Inspect guide contact, passage clearance or camera coverage.")
